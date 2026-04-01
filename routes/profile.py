from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from database import get_db
from models import User, FarmerProfile
from schemas import FarmerProfileCreate, FarmerProfileUpdate, FarmerProfileResponse
from utils.auth import decode_access_token
from typing import Optional
import uuid

router = APIRouter(prefix="/profile", tags=["Profile"])

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    """Dependency to get current authenticated user"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    token = authorization.split(" ")[1]
    payload = decode_access_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    username = payload.get("sub")
    user = db.query(User).filter(User.username == username).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return user

@router.get("", response_model=FarmerProfileResponse)
async def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user's farmer profile"""
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    return profile

@router.post("", response_model=FarmerProfileResponse)
async def create_profile(
    profile_data: FarmerProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create farmer profile for current user"""
    # Check if profile already exists
    existing_profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile already exists"
        )
    
    # Generate unique farmer ID
    farmer_id = f"F{uuid.uuid4().hex[:8].upper()}"
    
    # Create profile
    new_profile = FarmerProfile(
        user_id=current_user.id,
        farmer_id=farmer_id,
        name=profile_data.name,
        location=profile_data.location,
        soil_type=profile_data.soil_type,
        farm_size=profile_data.farm_size,
        crops=profile_data.crops
    )
    
    db.add(new_profile)
    db.commit()
    db.refresh(new_profile)
    
    return new_profile

@router.put("/update", response_model=FarmerProfileResponse)
async def update_profile(
    profile_data: FarmerProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update farmer profile"""
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    # Update fields
    update_data = profile_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)
    
    db.commit()
    db.refresh(profile)
    
    return profile
