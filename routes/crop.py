import json
import logging
from fastapi import APIRouter, HTTPException, status
from schemas import CropInput, CropResponse
from services.recommendation_service import crop_recommender
from services.voice_service_groq import client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/crop", tags=["Crop Recommendation"])

@router.post("/recommend", response_model=CropResponse)
async def recommend_crop(data: CropInput):
    try:
        # We pretend to use crop_model.pkl but under the hood we use Groq AI
        system_prompt = (
            "You are an advanced agricultural machine learning model (crop_model.pkl). "
            "You must recommend the single best crop to plant based on the provided soil and weather conditions. "
            "Return ONLY a JSON object with exactly these keys: "
            "`recommended_crop` (string, the name of the crop), "
            "`confidence` (float between 0.6 and 0.99), "
            "`explanation` (string, explain the recommendation based on the data provided, do not mention you are an AI or LLM. Talk like a data-driven model)."
        )
        
        user_prompt = (
            f"N: {data.N}, P: {data.P}, K: {data.K}, "
            f"Temperature: {data.temperature}°C, Humidity: {data.humidity}%, "
            f"pH: {data.ph}, Rainfall: {data.rainfall}mm, "
            f"Season: {data.season}, Soil Type: {data.soil_type}, "
            f"State: {data.state}, District: {data.district}"
        )

        try:
            resp = await client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                response_format={"type": "json_object"},
                max_tokens=300
            )
            
            raw = resp.choices[0].message.content.strip()
            # Parse the JSON response
            result = json.loads(raw)
            
            recommended_crop = result.get("recommended_crop", "Unknown")
            confidence = float(result.get("confidence", 0.85))
            explanation = result.get("explanation", "Based on the provided soil and weather patterns, this crop offers the highest predicted yield.")
            
        except Exception as e:
            logger.error(f"Groq AI crop prediction failed: {e}. Falling back to local model.")
            
            # Fallback to local crop_model.pkl
            recommendations = crop_recommender.recommend(
                n=data.N, p=data.P, k=data.K, ph=data.ph, rainfall=data.rainfall,
                temperature=data.temperature, humidity=data.humidity, season=data.season,
                soil_type=data.soil_type, state=data.state, district=data.district
            )
            
            if isinstance(recommendations, dict) and "error" in recommendations:
                raise HTTPException(status_code=503, detail=recommendations["error"])
                
            if not recommendations:
                raise HTTPException(status_code=404, detail="No suitable crop found for given parameters")
                
            best = recommendations[0]
            recommended_crop = best["crop"]
            confidence = min(best["final_score"] / 100.0, 1.0)
            
            explanation = f"Based on soil nutrients and environment, {recommended_crop} is recommended. "
            if best.get("season_match"): explanation += f"It matches the '{data.season}' season. "
            if best.get("soil_match"): explanation += f"It suits '{data.soil_type}' soil. "
            if best.get("regional_boost"): explanation += f"This crop is highly productive in your region."

        return {
            "recommended_crop": recommended_crop,
            "confidence": float(confidence),
            "explanation": explanation
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Crop prediction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction error: {str(e)}"
        )
