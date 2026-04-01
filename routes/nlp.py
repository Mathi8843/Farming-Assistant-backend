from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
from services.nlp_service import nlp_service

router = APIRouter(prefix="/nlp", tags=["NLP"])

class NLPRequest(BaseModel):
    text: str
    context: Optional[Dict[str, Any]] = None

class NLPResponse(BaseModel):
    intent: str
    confidence: float
    entities: Dict[str, Any]
    original_text: str
    message: Optional[str] = None

@router.post("/intent", response_model=NLPResponse)
async def detect_intent(request: NLPRequest):
    """
    Detect user intent from text input.
    Returns the detected intent, confidence score, and extracted entities.
    """
    try:
        if not request.text:
            raise HTTPException(status_code=400, detail="Text input is required")
            
        result = nlp_service.process_query(request.text)
        
        return NLPResponse(
            intent=result.get("intent", "UNKNOWN"),
            confidence=result.get("confidence", 0.0),
            entities=result.get("entities", {}),
            original_text=result.get("original_text", request.text),
            message=result.get("message")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"NLP processing failed: {str(e)}")
