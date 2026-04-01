from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

# Auth Schemas
class UserCreate(BaseModel):
    username: str
    password: str
    email: Optional[EmailStr] = None

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# Profile Schemas
class FarmerProfileCreate(BaseModel):
    name: str
    location: str
    soil_type: str
    farm_size: float
    crops: Optional[str] = None

class FarmerProfileUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    soil_type: Optional[str] = None
    farm_size: Optional[float] = None
    crops: Optional[str] = None

class FarmerProfileResponse(BaseModel):
    id: int
    farmer_id: str
    name: str
    location: str
    soil_type: str
    farm_size: float
    crops: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Crop/ML Schemas
class CropInput(BaseModel):
    N: float
    P: float
    K: float
    temperature: float
    humidity: float
    ph: float
    rainfall: float
    season: str
    soil_type: str
    state: Optional[str] = None
    district: Optional[str] = None

class CropResponse(BaseModel):
    recommended_crop: str
    confidence: float
    explanation: Optional[str] = None

# Weather Schemas
class WeatherResponse(BaseModel):
    temperature: float
    weather_code: int
    location: str
    latitude: float
    longitude: float
    daily_forecast: list

# Market Schemas
class MarketItem(BaseModel):
    crop: str
    unit: str
    current_price: float
    trend: str
    last_updated: str
    market: str
    prediction: str

class MarketResponse(BaseModel):
    items: list[MarketItem]
    last_updated: Optional[str] = None
    source: Optional[str] = None

# Activity Schemas
class ActivityCreate(BaseModel):
    activity_type: str  # planting, watering, fertilizing, pesticide, harvesting
    crop: Optional[str] = None
    activity_date: datetime
    quantity: Optional[float] = None
    unit: Optional[str] = None
    notes: Optional[str] = None

class ActivityUpdate(BaseModel):
    activity_type: Optional[str] = None
    crop: Optional[str] = None
    activity_date: Optional[datetime] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    notes: Optional[str] = None

class ActivityResponse(BaseModel):
    id: int
    farmer_id: str
    activity_type: str
    crop: Optional[str] = None
    activity_date: datetime
    quantity: Optional[float] = None
    unit: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ─── Price Alert Schemas ───────────────────────────────────────────────────────

class PriceAlertCreate(BaseModel):
    commodity: str
    condition: str = "above"          # 'above' or 'below'
    threshold_per_kg: float           # ₹ per kg
    state: Optional[str] = None
    district: Optional[str] = None

class PriceAlertUpdate(BaseModel):
    condition: Optional[str] = None
    threshold_per_kg: Optional[float] = None
    state: Optional[str] = None
    district: Optional[str] = None
    is_active: Optional[bool] = None

class PriceAlertResponse(BaseModel):
    id: int
    farmer_id: str
    commodity: str
    condition: str
    threshold_per_kg: float
    state: Optional[str] = None
    district: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class TriggeredAlert(BaseModel):
    alert_id: Optional[int] = None
    commodity: Optional[str] = None
    condition: str
    threshold_per_kg: float
    actual_modal_price_per_kg: Optional[float] = None
    market: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    arrival_date: Optional[str] = None
    message: str


# ─── Weather Alert Schemas ─────────────────────────────────────────────────────

VALID_WEATHER_ALERT_TYPES = {"heat", "cold", "rain_above", "rain_probability", "wind", "uv"}

class WeatherAlertCreate(BaseModel):
    alert_type: str        # 'heat' | 'cold' | 'rain_above' | 'rain_probability' | 'wind' | 'uv'
    threshold: float       # units depend on type (°C, mm, %, km/h, index)

class WeatherAlertUpdate(BaseModel):
    threshold: Optional[float] = None
    is_active: Optional[bool]  = None

class WeatherAlertResponse(BaseModel):
    id: int
    farmer_id: str
    alert_type: str
    threshold: float
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class TriggeredWeatherAlert(BaseModel):
    alert_id:   Optional[int]   = None
    alert_type: str
    threshold:  float
    actual:     float
    date:       str
    code:       Optional[int]   = None
    label:      Optional[str]   = None
    advisories: Optional[list]  = None
    message:    str
    severity:   str             = "medium"   # 'high' | 'medium'
