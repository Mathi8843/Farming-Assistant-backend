from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from pydantic import BaseModel
from typing import Optional
import shutil
import os
import logging
import uuid

from services.voice_service_groq import (
    transcribe_audio,
    translate_to_tamil,
    translate_tamil_to_english,
    generate_farmer_response
)
from services.nlp_service import nlp_service
from services import market_service, weather_service
from services.qa_service import qa_service
from services.context_service import context_manager

router = APIRouter(prefix="/voice", tags=["Voice Assistant"])
logger = logging.getLogger(__name__)


# ── Shared pipeline (steps 2–6): NLP → Data → QA → LLM ─────────────────────
async def run_full_pipeline(
    transcript: str,
    preferred_language: Optional[str],
    detected_language: str,
    session_id: str,
) -> dict:
    """
    Shared core for both voice and text input:
      2. Translate to English if Tamil (for NLP engine)
      3. NLP intent + entity detection
      4. Resolve entities via conversation context (slot filling)
      5. Fetch live market / weather data
      5.5. QA knowledge-base retrieval
      6. LLM response generation (with history)
    Returns the response dict ready to send to the client.
    """
    session = context_manager.get_or_create(session_id)

    is_tamil = detected_language in ["ta", "tamil"]

    # Determine response language
    if preferred_language in ["ta", "en"]:
        response_language = preferred_language
    else:
        response_language = "ta" if is_tamil else "en"

    # ── 2. Translate for NLP (English-only NLP engine) ───────────────────────
    text_for_nlp = transcript
    if is_tamil:
        try:
            text_for_nlp = await translate_tamil_to_english(transcript)
            logger.info(f"NLP text='{text_for_nlp}'")
        except Exception:
            text_for_nlp = transcript  # Best-effort

    # ── 3. Intent detection + entity resolution ───────────────────────────────
    nlp_result = nlp_service.process_query(text_for_nlp)
    intent = nlp_result.get("intent", "UNKNOWN")
    raw_entities = nlp_result.get("entities", {})

    # Resolve entities using conversation history (slot filling)
    entities = session.resolve_entities(raw_entities)
    logger.info(f"Intent={intent}, Entities={entities}")

    # ── 4. Decision Engine: Fetch live data ──────────────────────────────────
    facts = {}

    if intent == "MARKET_PRICE":
        try:
            crop = entities.get("crop")
            location = entities.get("location")

            common_states = [
                "tamil nadu", "tamilnadu", "kerala", "karnataka",
                "andhra pradesh", "telangana", "maharashtra", "delhi",
                "punjab", "haryana", "uttar pradesh", "gujarat",
                "rajasthan", "west bengal", "odisha"
            ]
            state = location if location and any(s in (location or "").lower() for s in common_states) else None
            district = location if location and not state else None

            prices = market_service.get_market_prices(state=state, district=district, commodity=crop)

            if crop:
                match = next((p for p in prices if crop.lower() in p["crop"].lower()), None)
                if match:
                    facts["price_info"] = match
                else:
                    facts["error"] = f"Price for {crop} not found."
                    facts["available_crops"] = [p["crop"] for p in prices[:3]]
            else:
                facts["market_summary"] = prices[:3]

        except Exception as e:
            logger.error(f"Market service error: {e}")
            facts["error"] = "Market data temporarily unavailable."

    elif intent == "WEATHER":
        try:
            location = entities.get("location")
            if location:
                lat, lon = weather_service.get_coordinates(location)
                if lat and lon:
                    weather_data = weather_service.fetch_weather(lat, lon)
                    if weather_data and "daily" in weather_data:
                        daily = weather_data["daily"]
                        facts["weather"] = {
                            "location": location,
                            "max_temp": daily["temperature_2m_max"][0],
                            "min_temp": daily["temperature_2m_min"][0],
                            "precip_prob": daily["precipitation_probability_max"][0],
                        }
                    else:
                        facts["status"] = "Weather service unavailable."
                else:
                    facts["error"] = f"Location '{location}' not found."
            else:
                facts["status"] = "No location in query."
        except Exception as e:
            logger.error(f"Weather service error: {e}")
            facts["error"] = "Weather data temporarily unavailable."

    # ── 4.5. QA knowledge-base retrieval ─────────────────────────────────────
    if intent not in ["MARKET_PRICE", "WEATHER", "GREETING", "PROFILE_UPDATE", "ACTIVITY_LOG"]:
        try:
            qa_answer = qa_service.get_answer(text_for_nlp)
            if qa_answer:
                facts["custom_knowledge_base"] = qa_answer
                logger.info("QA hit found.")
        except Exception as e:
            logger.error(f"QA service error: {e}")

    # ── 5. Update session with user turn ──────────────────────────────────────
    session.add_turn("user", transcript, intent=intent, entities=entities)

    # ── 6. Generate LLM response (with conversation history) ─────────────────
    conversation_history = session.get_context_for_llm()[:-1]
    try:
        farmer_response_text = await generate_farmer_response(
            query=transcript,
            facts=facts,
            intent=intent,
            language=response_language,
            conversation_history=conversation_history,
        )
    except Exception as llm_err:
        logger.error(f"LLM error: {llm_err}")
        farmer_response_text = (
            "மன்னிக்கவும், இப்போது பதில் தர முடியவில்லை."
            if response_language == "ta"
            else "I couldn't generate a response. Please try again."
        )

    # Save assistant reply to context
    session.add_turn("assistant", farmer_response_text)

    nlp_result["message"] = farmer_response_text
    nlp_result["tamil_message"] = farmer_response_text

    return {
        "transcript": transcript,
        "detected_language": detected_language,
        "language": response_language,
        "translated_text": text_for_nlp if is_tamil else None,
        **nlp_result,
        "message": farmer_response_text,
        "facts": facts,
        "session_id": session_id,
    }


# ── Voice endpoint (audio upload → STT → full pipeline) ─────────────────────
@router.post("/process")
async def process_voice(
    file: UploadFile = File(...),
    preferred_language: Optional[str] = Form(None),
    session_id: Optional[str] = Form(None),
):
    """
    Full voice pipeline:
      1. Transcribe audio   (Groq Whisper)
      2-6. Shared NLP → Data → QA → LLM pipeline
    """
    if not session_id:
        session_id = str(uuid.uuid4())

    temp_file_path = f"temp_{file.filename}"

    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"Audio saved: {temp_file_path}")

        # ── 1. Transcribe ────────────────────────────────────────────────────
        try:
            transcription_result = await transcribe_audio(file_path=temp_file_path)
        except (FileNotFoundError, ValueError) as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as stt_err:
            logger.error(f"STT failed: {stt_err}")
            raise HTTPException(
                status_code=503,
                detail="Speech recognition unavailable. Please check your API key and try again."
            )

        transcript = transcription_result.get("text", "").strip()
        detected_language = transcription_result.get("language", "en")

        if not transcript:
            raise HTTPException(
                status_code=400,
                detail="Could not understand the audio. Please speak clearly for at least 2 seconds."
            )

        logger.info(f"Transcript='{transcript}' lang={detected_language}")

        return await run_full_pipeline(
            transcript=transcript,
            preferred_language=preferred_language,
            detected_language=detected_language,
            session_id=session_id,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected voice error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {str(e)}")

    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)


# ── Text endpoint (typed input → same full pipeline, no STT) ─────────────────
class TextQueryRequest(BaseModel):
    text: str
    preferred_language: Optional[str] = None
    session_id: Optional[str] = None


@router.post("/text")
async def process_text(request: TextQueryRequest):
    """
    Text input pipeline — identical to voice but skips STT.
    Accepts typed text and runs the full:
      NLP → Market/Weather data → QA knowledge-base → LLM response
    pipeline, including conversation context and multi-turn session support.
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Text input is required.")

    session_id = request.session_id or str(uuid.uuid4())
    text = request.text.strip()

    # Detect if the text looks like Tamil (Unicode range U+0B80–U+0BFF)
    tamil_char_count = sum(1 for c in text if '\u0B80' <= c <= '\u0BFF')
    detected_language = "ta" if tamil_char_count > len(text) * 0.2 else "en"

    logger.info(f"Text query: '{text[:80]}' detected_lang={detected_language}")

    try:
        return await run_full_pipeline(
            transcript=text,
            preferred_language=request.preferred_language,
            detected_language=detected_language,
            session_id=session_id,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Text pipeline error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Text processing failed: {str(e)}")
