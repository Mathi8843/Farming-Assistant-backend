import os
from groq import AsyncGroq
from dotenv import load_dotenv
import logging
from typing import List, Dict

load_dotenv()

logger = logging.getLogger(__name__)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    logger.error("GROQ_API_KEY not found in environment variables.")

client = AsyncGroq(api_key=api_key)


async def transcribe_audio(file_path: str) -> dict:
    """
    Transcribe audio using Groq Whisper.

    Returns:
        dict with 'text' (str) and 'language' (str).
    Raises:
        FileNotFoundError, ValueError, or Groq API exceptions.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    file_size = os.path.getsize(file_path)
    logger.info(f"Transcribing: {file_path} ({file_size} bytes)")

    if file_size < 1000:
        raise ValueError("Recording too short. Please hold the button and speak clearly.")

    with open(file_path, "rb") as f:
        transcription = await client.audio.transcriptions.create(
            file=(os.path.basename(file_path), f.read()),
            model="whisper-large-v3",
            response_format="verbose_json",
            temperature=0.0
        )

    detected_language = getattr(transcription, "language", "en")
    text = (transcription.text or "").strip()
    logger.info(f"Transcribed: '{text[:80]}' (lang={detected_language})")

    return {"text": text, "language": detected_language}


async def translate_tamil_to_english(tamil_text: str) -> str:
    """Translate Tamil → English for NLP processing."""
    try:
        resp = await client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a Tamil to English translator specialised in agriculture. "
                        "Return only the English translation, nothing else. "
                        "Always provide the full, complete translation."
                    )
                },
                {"role": "user", "content": tamil_text}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.1,
            max_tokens=512
        )
        english = resp.choices[0].message.content.strip()
        logger.info(f"Ta→En: '{tamil_text[:60]}' → '{english[:60]}'")
        return english
    except Exception as e:
        logger.error(f"Tamil→English translation error: {e}")
        return tamil_text


async def translate_to_tamil(text: str) -> str:
    """Translate English → Tamil."""
    try:
        resp = await client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Translate to Tamil. Return only the Tamil translation. "
                        "Always provide the full, complete translation without cutting off."
                    )
                },
                {"role": "user", "content": text}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            max_tokens=512
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"English→Tamil translation error: {e}")
        return text


async def generate_farmer_response(
    query: str,
    facts: dict,
    intent: str,
    language: str = "ta",
    conversation_history: List[Dict[str, str]] = None
) -> str:
    """
    Generate a natural farmer response using Groq LLM.

    Args:
        query:                User's current message (original language).
        facts:                Structured data from market/weather/QA services.
        intent:               Detected intent label.
        language:             'ta' (Tamil) or 'en' (English).
        conversation_history: Previous turns in LLM message format.
    """
    if conversation_history is None:
        conversation_history = []

    # --- System prompt ---
    if language == "ta":
        system_prompt = (
            "நீங்கள் தமிழ்நாட்டில் உள்ள ஒரு அனுபவமிக்க விவசாயி மற்றும் விவசாய நிபுணர். "
            "எளிமையான, அன்பான பேச்சு வழக்கு தமிழில் பதிலளிக்கவும். "
            "'தம்பி', 'ஐயா', 'நம்ம', 'பாருங்க' போன்ற வார்த்தைகளை பயன்படுத்தவும். "
            "நீங்கள் ஒரு SPECIALIZED AGRICULTURAL ASSISTANT. "
            "விவசாயம்/பயிர்/வானிலை/விலைகள்/மண்/விதை/உரம்/நீர்ப்பாசனம்/பூச்சி நியாயமான கேள்விகளுக்கு மட்டும் பதிலளிக்கவும். "
            "விவசாயம் சம்பந்தமில்லாத கேள்விகளுக்கு தமிழில் மறுக்கவும். "
            "உரையாடல் வரலாற்றை கவனமாகப் பின்பற்றவும் - முன்னைய கேள்வியை மனதில் கொண்டு பதிலளிக்கவும். "
            "IMPORTANT: Always complete your response fully. Never cut off mid-sentence. "
            "முழுமையான வாக்கியங்களில் பதிலளிக்கவும், பதில் அரைகுறையாக நிறுத்தாதீர்கள்."
        )
    else:
        system_prompt = (
            "You are a wise, experienced Indian farmer and agricultural expert. "
            "You are a SPECIALIZED AGRICULTURAL ASSISTANT. "
            "Answer ONLY farming/crop/weather/market/soil/irrigation/pest questions. "
            "For non-agricultural queries, politely decline. "
            "IMPORTANT: The conversation history is provided. Use it to answer follow-up questions "
            "like 'What about wheat?' or 'And in Chennai?' intelligently without asking the user to repeat themselves. "
            "Use available FACTS first, then your own agricultural knowledge. "
            "Give a complete, detailed, practical answer of 4-6 sentences. "
            "CRITICAL: Always finish your response completely. Never stop mid-sentence."
        )

    # --- Build message list (history + current) ---
    system_msg = {"role": "system", "content": system_prompt}

    user_content = (
        f"User Query: {query}\n"
        f"Intent: {intent}\n"
        f"Verified Data: {facts}\n\n"
        f"Answer in {'Tamil' if language == 'ta' else 'English'} only."
    )

    messages = [system_msg]

    # Inject the last few turns for context (skip the very first turn if it's this same message)
    for turn in conversation_history[-4:]:          # last 4 turns max
        messages.append({"role": turn["role"], "content": turn["content"]})

    messages.append({"role": "user", "content": user_content})

    try:
        resp = await client.chat.completions.create(
            messages=messages,
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=1024
        )
        response_text = resp.choices[0].message.content.strip()
        logger.info(f"LLM ({language}): {response_text[:80]}...")
        return response_text
    except Exception as e:
        logger.error(f"LLM response error: {e}")
        if language == "ta":
            return "மன்னிக்கவும், இப்போது பதில் தர முடியவில்லை. மீண்டும் முயற்சிக்கவும்."
        return "Sorry, I couldn't generate a response right now. Please try again."


async def generate_disease_analysis(
    disease_name: str,
    crop_name: str,
    label: str,
    is_healthy: bool,
    fallback_symptoms: str,
    fallback_treatment: list,
    language: str = "en"
) -> dict:
    """
    Ask Groq LLaMA to produce a rich, fully bilingual disease analysis.
    Returns a dict with keys:
      symptoms, symptoms_ta,
      chemical_treatment (each item: name, name_ta, dosage, frequency),
      organic_treatment, organic_treatment_ta,
      prevention, prevention_ta,
      urgency, llm_summary, llm_summary_ta
    Falls back to static data if the LLM call fails.
    """
    import json as _json

    if is_healthy:
        system_prompt = (
            "You are a professional agronomist. "
            "The plant image shows a HEALTHY plant. "
            "Return care and maintenance recommendations as JSON with EXACTLY these keys:\n"
            '{"symptoms": ["Observation 1 in English"], '
            '"symptoms_ta": ["Tamil observation 1"], '
            '"chemical_treatment": [], '
            '"organic_treatment": ["care tip 1 in English", "care tip 2", "care tip 3"], '
            '"organic_treatment_ta": ["Tamil care tip 1", "Tamil care tip 2", "Tamil care tip 3"], '
            '"prevention": ["prevention 1 in English", "prevention 2", "prevention 3"], '
            '"prevention_ta": ["Tamil prevention 1", "Tamil prevention 2", "Tamil prevention 3"], '
            '"urgency": "low", '
            '"llm_summary": "2-3 sentence English paragraph summary", '
            '"llm_summary_ta": "2-3 sentence Tamil paragraph summary in Tamil script"}\n'
            "Rules:\n"
            "- All *_ta fields MUST be in Tamil script (not transliteration)\n"
            "- symptoms_ta, organic_treatment_ta, prevention_ta must match count of their English counterparts\n"
            "Return ONLY valid JSON, no markdown, no extra text."
        )
        user_msg = f"Crop: {crop_name}. Status: Healthy. Provide care tips."
    else:
        system_prompt = (
            "You are a professional agronomist and plant pathologist. "
            "Return a structured JSON with EXACTLY these keys:\n"
            '{"symptoms": ["symptom 1 in English", "symptom 2", "symptom 3"], '
            '"symptoms_ta": ["Tamil symptom 1", "Tamil symptom 2", "Tamil symptom 3"], '
            '"chemical_treatment": [{"name": "English pesticide name", "name_ta": "Tamil name", "dosage": "amount/L", "frequency": "How often"}], '
            '"organic_treatment": ["organic tip 1 in English", "organic tip 2"], '
            '"organic_treatment_ta": ["Tamil organic tip 1", "Tamil organic tip 2"], '
            '"prevention": ["prevention step 1 in English", "prevention step 2", "prevention step 3"], '
            '"prevention_ta": ["Tamil prevention 1", "Tamil prevention 2", "Tamil prevention 3"], '
            '"urgency": "high|medium|low", '
            '"llm_summary": "2-3 sentence English summary for a farmer", '
            '"llm_summary_ta": "2-3 sentence Tamil summary in Tamil script"}\n'
            "Rules:\n"
            "- symptoms/symptoms_ta: 3-5 specific visual symptoms\n"
            "- chemical_treatment: 2-3 pesticide/fungicide products with realistic dosages\n"
            "- organic_treatment/organic_treatment_ta: 2-3 organic/biological alternatives\n"
            "- prevention/prevention_ta: 3 actionable steps for next season\n"
            "- urgency: 'high' if crop loss imminent, 'medium' if spreading, 'low' if early stage\n"
            "- All *_ta fields MUST be in Tamil script (not English transliteration)\n"
            "- Array counts must match between English and Tamil equivalents\n"
            "Return ONLY valid JSON. No markdown, no extra text."
        )
        user_msg = f"Disease detected: {disease_name}\nCrop: {crop_name}\nLabel: {label}"

    try:
        resp = await client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_msg},
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.3,
            max_tokens=1500
        )
        raw = resp.choices[0].message.content.strip()
        logger.info(f"Disease LLM raw: {raw[:120]}...")

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = "\n".join(raw.split("\n")[1:])
        if raw.endswith("```"):
            raw = raw[:raw.rfind("```")]
        raw = raw.strip()

        analysis = _json.loads(raw)

        # Guarantee all keys exist with sensible defaults
        analysis.setdefault("symptoms",             [fallback_symptoms])
        analysis.setdefault("symptoms_ta",          [])
        analysis.setdefault("chemical_treatment",   [])
        analysis.setdefault("organic_treatment",    [])
        analysis.setdefault("organic_treatment_ta", [])
        analysis.setdefault("prevention",           [])
        analysis.setdefault("prevention_ta",        [])
        analysis.setdefault("urgency",              "medium")
        analysis.setdefault("llm_summary",          "")
        analysis.setdefault("llm_summary_ta",       "")

        # Ensure each chemical treatment item has name_ta
        for item in analysis.get("chemical_treatment", []):
            if isinstance(item, dict):
                item.setdefault("name_ta", item.get("name", ""))

        return analysis

    except Exception as e:
        logger.error(f"Disease LLM error: {e}. Using fallback static data.")
        return {
            "symptoms":             [fallback_symptoms],
            "symptoms_ta":          [],
            "chemical_treatment":   [{"name": t, "name_ta": t, "dosage": "", "frequency": ""} for t in fallback_treatment[:2]],
            "organic_treatment":    fallback_treatment[2:4] if len(fallback_treatment) > 2 else [],
            "organic_treatment_ta": [],
            "prevention":           fallback_treatment[-2:] if len(fallback_treatment) >= 2 else [],
            "prevention_ta":        [],
            "urgency":              "medium",
            "llm_summary":          fallback_symptoms,
            "llm_summary_ta":       "",
        }


