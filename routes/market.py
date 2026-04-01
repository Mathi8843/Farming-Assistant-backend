from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from typing import Optional, List

from services.market_service import fetch_prices, fetch_filter_options, evaluate_alerts, detect_price_anomalies
from database import get_db
from models import PriceAlert, FarmerProfile
from schemas import PriceAlertCreate, PriceAlertUpdate, PriceAlertResponse, TriggeredAlert
from routes.auth import get_current_user

router = APIRouter(prefix="/market", tags=["Market Prices"])


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _get_farmer_id(current_user: dict, db: Session) -> str:
    user_id = current_user.get("id")
    profile = db.query(FarmerProfile).filter(
        FarmerProfile.user_id == user_id
    ).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Farmer profile not found")
    return profile.farmer_id


# ─── Price Endpoints ──────────────────────────────────────────────────────────

@router.get("/prices")
async def get_prices(
    state: Optional[str] = Query(None),
    district: Optional[str] = Query(None),
    commodity: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """
    Proxy to Agmarknet (data.gov.in) market price API.
    Each record now includes price_per_kg fields alongside the
    standard per-quintal values.
    """
    try:
        result = await fetch_prices(
            state=state,
            district=district,
            commodity=commodity,
            limit=limit,
            offset=offset,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch market prices: {str(e)}")


@router.get("/options")
async def get_filter_options():
    """
    Returns all available filter options (states, districts, markets, commodities, varieties).
    This is a heavy call — cache results on the client side.
    """
    try:
        options = fetch_filter_options()
        return options
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to load filter options: {str(e)}")


@router.get("/anomalies")
async def get_price_anomalies(
    state: Optional[str] = Query(None),
    district: Optional[str] = Query(None),
    commodity: Optional[str] = Query(None),
    spike_pct: float = Query(20.0, ge=5.0, le=200.0),
    limit: int = Query(50, ge=1, le=100),
):
    """
    Fetch live prices and auto-detect volatile commodities whose
    min-max spread exceeds spike_pct % of the modal price.
    """
    try:
        result = await fetch_prices(
            state=state,
            district=district,
            commodity=commodity,
            limit=limit,
            offset=0,
        )
        anomalies = detect_price_anomalies(result["records"], spike_pct=spike_pct)
        return {"anomalies": anomalies, "total_checked": len(result["records"])}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to detect anomalies: {str(e)}")


# ─── Price Alert CRUD ─────────────────────────────────────────────────────────

@router.post("/alerts", response_model=PriceAlertResponse, status_code=201)
async def create_alert(
    body: PriceAlertCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new price threshold alert for the logged-in farmer."""
    farmer_id = _get_farmer_id(current_user, db)
    if body.condition not in ("above", "below"):
        raise HTTPException(status_code=400, detail="condition must be 'above' or 'below'")

    alert = PriceAlert(
        farmer_id=farmer_id,
        commodity=body.commodity.strip().title(),
        condition=body.condition,
        threshold_per_kg=body.threshold_per_kg,
        state=body.state,
        district=body.district,
        is_active=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/alerts", response_model=List[PriceAlertResponse])
async def list_alerts(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all price alerts belonging to the logged-in farmer."""
    farmer_id = _get_farmer_id(current_user, db)
    alerts = db.query(PriceAlert).filter(PriceAlert.farmer_id == farmer_id).all()
    return alerts


@router.put("/alerts/{alert_id}", response_model=PriceAlertResponse)
async def update_alert(
    alert_id: int,
    body: PriceAlertUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update a price alert (threshold, condition, active status)."""
    farmer_id = _get_farmer_id(current_user, db)
    alert = db.query(PriceAlert).filter(
        PriceAlert.id == alert_id,
        PriceAlert.farmer_id == farmer_id,
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if body.condition is not None:
        if body.condition not in ("above", "below"):
            raise HTTPException(status_code=400, detail="condition must be 'above' or 'below'")
        alert.condition = body.condition
    if body.threshold_per_kg is not None:
        alert.threshold_per_kg = body.threshold_per_kg
    if body.state is not None:
        alert.state = body.state
    if body.district is not None:
        alert.district = body.district
    if body.is_active is not None:
        alert.is_active = body.is_active

    db.commit()
    db.refresh(alert)
    return alert


@router.delete("/alerts/{alert_id}", status_code=204)
async def delete_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete a price alert."""
    farmer_id = _get_farmer_id(current_user, db)
    alert = db.query(PriceAlert).filter(
        PriceAlert.id == alert_id,
        PriceAlert.farmer_id == farmer_id,
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()


@router.get("/alerts/check", response_model=List[TriggeredAlert])
async def check_alerts(
    state: Optional[str] = Query(None),
    district: Optional[str] = Query(None),
    commodity: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Fetch live prices for the given filters, then evaluate all active
    alerts for the logged-in farmer. Returns any triggered alerts.
    """
    farmer_id = _get_farmer_id(current_user, db)
    user_alerts = db.query(PriceAlert).filter(
        PriceAlert.farmer_id == farmer_id,
        PriceAlert.is_active == True,
    ).all()

    if not user_alerts:
        return []

    try:
        result = await fetch_prices(
            state=state,
            district=district,
            commodity=commodity,
            limit=100,
            offset=0,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch prices for alert check: {str(e)}")

    alert_dicts = [
        {
            "id": a.id,
            "commodity": a.commodity,
            "condition": a.condition,
            "threshold_per_kg": a.threshold_per_kg,
            "farmer_id": a.farmer_id,
        }
        for a in user_alerts
    ]
    triggered = evaluate_alerts(result["records"], alert_dicts)
    return triggered
