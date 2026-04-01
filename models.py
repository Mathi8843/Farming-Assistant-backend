from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    profile = relationship("FarmerProfile", back_populates="user", uselist=False)

class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    farmer_id = Column(String(50), unique=True, index=True)
    name = Column(String(100), nullable=False)
    location = Column(String(200), nullable=False)
    soil_type = Column(String(50), nullable=False)
    farm_size = Column(Float, nullable=False)  # in acres
    crops = Column(Text, nullable=True)  # JSON string of crop history
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    user = relationship("User", back_populates="profile")

class CropRecommendation(Base):
    __tablename__ = "crop_recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(String(50), ForeignKey("farmer_profiles.farmer_id"))
    season = Column(String(20), nullable=False)
    recommended_crops = Column(Text, nullable=False)  # JSON string
    confidence_scores = Column(Text, nullable=False)  # JSON string
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class DiseaseDetection(Base):
    __tablename__ = "disease_detections"
    
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(String(50), ForeignKey("farmer_profiles.farmer_id"))
    image_path = Column(String(255), nullable=False)
    detected_disease = Column(String(100), nullable=False)
    confidence = Column(Float, nullable=False)
    explanation = Column(Text, nullable=True)
    recommendations = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Activity(Base):
    __tablename__ = "activities"
    
    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(String(50), ForeignKey("farmer_profiles.farmer_id"), nullable=False)
    activity_type = Column(String(50), nullable=False)  # planting, watering, fertilizing, etc.
    crop = Column(String(100), nullable=True)
    activity_date = Column(DateTime, nullable=False)
    quantity = Column(Float, nullable=True)
    unit = Column(String(20), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PriceAlert(Base):
    """User-defined price threshold alerts for market commodities."""
    __tablename__ = "price_alerts"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(String(50), ForeignKey("farmer_profiles.farmer_id"), nullable=False)
    commodity = Column(String(100), nullable=False)           # e.g. "Rice"
    # condition: 'above' or 'below'
    condition = Column(String(10), nullable=False, default="above")
    threshold_per_kg = Column(Float, nullable=False)           # ₹ per kg
    # optional filters
    state = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WeatherAlert(Base):
    """
    User-defined weather threshold alerts.
    alert_type: 'heat' | 'cold' | 'rain_above' | 'rain_probability' | 'wind' | 'uv'
    threshold : numeric value in the unit relevant to the alert_type
    """
    __tablename__ = "weather_alerts"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(String(50), ForeignKey("farmer_profiles.farmer_id"), nullable=False)
    # e.g. 'heat', 'cold', 'rain_above', 'rain_probability', 'wind', 'uv'
    alert_type = Column(String(30), nullable=False)
    threshold  = Column(Float, nullable=False)
    is_active  = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
