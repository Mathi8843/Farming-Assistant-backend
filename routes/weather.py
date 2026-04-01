"""
Weather routes — rich forecast + farming advisories + alert CRUD & check.

Endpoints:
  GET  /weather                  → rich current + 7-day forecast (farming advisories included)
  GET  /weather/alerts           → list user's weather alerts
  POST /weather/alerts           → create weather alert
  PUT  /weather/alerts/{id}      → update weather alert
  DELETE /weather/alerts/{id}    → delete weather alert
  GET  /weather/alerts/check     → evaluate active alerts against live forecast
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from services.weather_service import (
    get_coordinates,
    fetch_weather,
    evaluate_weather_alerts,
)
from routes.profile import get_current_user
from models import User, FarmerProfile, WeatherAlert
from database import get_db
from schemas import (
    WeatherAlertCreate,
    WeatherAlertUpdate,
    WeatherAlertResponse,
    TriggeredWeatherAlert,
    VALID_WEATHER_ALERT_TYPES,
)

router = APIRouter(prefix="/weather", tags=["Weather"])


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _get_profile_and_location(current_user: User, db: Session):
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    if not profile or not profile.location:
        raise HTTPException(status_code=404, detail="Profile or location not found")
    return profile


def _get_forecast(location: str) -> List[dict]:
    lat, lon = get_coordinates(location)
    if lat is None:
        raise HTTPException(status_code=400, detail="Could not resolve coordinates for your location")
    data = fetch_weather(lat, lon)
    if not data:
        raise HTTPException(status_code=502, detail="Failed to fetch weather forecast")
    return data, lat, lon


# ─── Main forecast endpoint ───────────────────────────────────────────────────

@router.get("")
async def get_weather_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Rich weather forecast for the farmer's registered location.
    Each day in daily_forecast now includes:
      precip_sum (mm), precip_prob (%), wind_max (km/h), uv_index,
      label (WMO description), is_severe flag, and farming advisories list.
    """
    profile = _get_profile_and_location(current_user, db)
    data, lat, lon = _get_forecast(profile.location)

    return {
        "temperature":    data["temperature"],
        "weather_code":   data["weather_code"],
        "wind_speed":     data.get("wind_speed"),
        "humidity":       data.get("humidity"),
        "location":       profile.location,
        "latitude":       lat,
        "longitude":      lon,
        "daily_forecast": data["daily_forecast"],
    }


# ─── Weather Alert CRUD ───────────────────────────────────────────────────────

@router.post("/alerts", response_model=WeatherAlertResponse, status_code=201)
async def create_weather_alert(
    body: WeatherAlertCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new weather threshold alert."""
    if body.alert_type not in VALID_WEATHER_ALERT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid alert_type. Must be one of: {sorted(VALID_WEATHER_ALERT_TYPES)}"
        )
    profile = _get_profile_and_location(current_user, db)
    alert = WeatherAlert(
        farmer_id=profile.farmer_id,
        alert_type=body.alert_type,
        threshold=body.threshold,
        is_active=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/alerts", response_model=List[WeatherAlertResponse])
async def list_weather_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all weather alerts for the logged-in farmer."""
    profile = _get_profile_and_location(current_user, db)
    alerts = db.query(WeatherAlert).filter(
        WeatherAlert.farmer_id == profile.farmer_id
    ).all()
    return alerts


@router.put("/alerts/{alert_id}", response_model=WeatherAlertResponse)
async def update_weather_alert(
    alert_id: int,
    body: WeatherAlertUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update threshold or active status of a weather alert."""
    profile = _get_profile_and_location(current_user, db)
    alert = db.query(WeatherAlert).filter(
        WeatherAlert.id == alert_id,
        WeatherAlert.farmer_id == profile.farmer_id,
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if body.threshold is not None:
        alert.threshold = body.threshold
    if body.is_active is not None:
        alert.is_active = body.is_active

    db.commit()
    db.refresh(alert)
    return alert


@router.delete("/alerts/{alert_id}", status_code=204)
async def delete_weather_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a weather alert."""
    profile = _get_profile_and_location(current_user, db)
    alert = db.query(WeatherAlert).filter(
        WeatherAlert.id == alert_id,
        WeatherAlert.farmer_id == profile.farmer_id,
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()


@router.get("/alerts/check", response_model=List[TriggeredWeatherAlert])
async def check_weather_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Fetch the 7-day forecast and evaluate all active weather alerts.
    Returns a list of triggered alerts with date, actual value, and advisory messages.
    """
    profile = _get_profile_and_location(current_user, db)

    active_alerts = db.query(WeatherAlert).filter(
        WeatherAlert.farmer_id == profile.farmer_id,
        WeatherAlert.is_active == True,
    ).all()

    if not active_alerts:
        return []

    data, _, _ = _get_forecast(profile.location)
    daily_forecast = data["daily_forecast"]

    alert_dicts = [
        {
            "id":         a.id,
            "alert_type": a.alert_type,
            "threshold":  a.threshold,
            "farmer_id":  a.farmer_id,
        }
        for a in active_alerts
    ]

    triggered = evaluate_weather_alerts(daily_forecast, alert_dicts)
    return triggered


# ─── Supported alert types info ───────────────────────────────────────────────

@router.get("/alert-types")
async def get_alert_types():
    """Returns meta-info about each supported alert type."""
    return {
        "types": [
            {"key": "heat",             "label": "Heat Alert",          "unit": "°C",    "description": "Trigger when max temperature exceeds threshold"},
            {"key": "cold",             "label": "Cold/Frost Alert",    "unit": "°C",    "description": "Trigger when min temperature drops below threshold"},
            {"key": "rain_above",       "label": "Heavy Rain Alert",    "unit": "mm",    "description": "Trigger when daily rainfall exceeds threshold"},
            {"key": "rain_probability", "label": "Rain Probability",    "unit": "%",     "description": "Trigger when rain probability exceeds threshold"},
            {"key": "wind",             "label": "Strong Wind Alert",   "unit": "km/h",  "description": "Trigger when max wind speed exceeds threshold"},
            {"key": "uv",               "label": "UV Index Alert",      "unit": "index", "description": "Trigger when UV index exceeds threshold"},
        ]
    }
