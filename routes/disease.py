from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from services.disease_service import disease_service
from services.voice_service_groq import generate_disease_analysis
from typing import Dict, Any, Optional

router = APIRouter(prefix="/disease", tags=["Disease Detection"])


@router.post("/predict")
async def detect_disease(
    file: UploadFile = File(...),
    preferred_language: Optional[str] = Form(None),
) -> Dict[str, Any]:
    """
    Detect plant disease from an image, then enrich the result via Groq LLM.

    Steps:
      1. CNN (Model.hdf5) predicts disease label + confidence
      2. Groq LLaMA generates rich symptoms, chemical/organic treatment, prevention & urgency
      3. Returns combined response; LLM step falls back to static data on failure
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image type")

    language = preferred_language if preferred_language in ("en", "ta") else "en"

    try:
        # ── Step 1: CNN prediction ────────────────────────────────────────────
        cnn_result = await disease_service.predict_disease(file)

        disease_name = cnn_result["disease"]
        label        = cnn_result.get("label", "")
        is_healthy   = cnn_result.get("is_healthy", False)
        confidence   = cnn_result["confidence"]

        # Extract crop name from label (e.g. "Tomato___Late_blight" → "Tomato")
        crop_name = label.split("___")[0].replace("_", " ").replace(",", "") if label else "Unknown"

        # Static fallbacks (already in disease_service)
        fallback_symptoms  = cnn_result.get("symptoms", "Signs of disease detected.")
        fallback_treatment = cnn_result.get("treatment", [])

        # ── Step 2: Groq LLM enrichment ───────────────────────────────────────
        llm_analysis = await generate_disease_analysis(
            disease_name     = disease_name,
            crop_name        = crop_name,
            label            = label,
            is_healthy       = is_healthy,
            fallback_symptoms  = fallback_symptoms,
            fallback_treatment = fallback_treatment,
            language         = language,
        )

        # ── Step 3: Merged response ────────────────────────────────────────────
        return {
            "prediction":         disease_name,
            "label":              label,
            "crop":               crop_name,
            "confidence":         confidence,
            "is_healthy":         is_healthy,
            "filename":           cnn_result["image_filename"],

            # LLM-enriched fields (with static fallback baked in)
            "symptoms":              llm_analysis.get("symptoms",             [fallback_symptoms]),
            "symptoms_ta":           llm_analysis.get("symptoms_ta",          []),
            "chemical_treatment":    llm_analysis.get("chemical_treatment",   []),
            "organic_treatment":     llm_analysis.get("organic_treatment",    []),
            "organic_treatment_ta":  llm_analysis.get("organic_treatment_ta", []),
            "prevention":            llm_analysis.get("prevention",           []),
            "prevention_ta":         llm_analysis.get("prevention_ta",        []),
            "urgency":               llm_analysis.get("urgency",              "medium"),
            "llm_summary":           llm_analysis.get("llm_summary",          ""),
            "llm_summary_ta":        llm_analysis.get("llm_summary_ta",       ""),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")
