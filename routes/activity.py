from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from database import get_db
from models import Activity
from schemas import ActivityCreate, ActivityUpdate, ActivityResponse
from routes.auth import get_current_user
import logging

router = APIRouter(prefix="/activity", tags=["Activity Logging"])
logger = logging.getLogger(__name__)

@router.post("", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_activity(
    activity: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Log a new farming activity"""
    try:
        farmer_id = current_user.get("farmer_id")
        if not farmer_id:
            raise HTTPException(status_code=400, detail="Farmer profile not found")
        
        new_activity = Activity(
            farmer_id=farmer_id,
            activity_type=activity.activity_type,
            crop=activity.crop,
            activity_date=activity.activity_date,
            quantity=activity.quantity,
            unit=activity.unit,
            notes=activity.notes
        )
        
        db.add(new_activity)
        db.commit()
        db.refresh(new_activity)
        
        logger.info(f"Activity logged: {activity.activity_type} for farmer {farmer_id}")
        return new_activity
        
    except Exception as e:
        logger.error(f"Error creating activity: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to log activity: {str(e)}")


@router.get("", response_model=List[ActivityResponse])
async def get_activities(
    skip: int = 0,
    limit: int = 100,
    activity_type: Optional[str] = None,
    crop: Optional[str] = None,
    days: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get activity timeline for the current farmer"""
    try:
        farmer_id = current_user.get("farmer_id")
        if not farmer_id:
            raise HTTPException(status_code=400, detail="Farmer profile not found")
        
        query = db.query(Activity).filter(Activity.farmer_id == farmer_id)
        
        # Optional filters
        if activity_type:
            query = query.filter(Activity.activity_type == activity_type)
        
        if crop:
            query = query.filter(Activity.crop == crop)
        
        if days:
            cutoff_date = datetime.now() - timedelta(days=days)
            query = query.filter(Activity.activity_date >= cutoff_date)
        
        activities = query.order_by(Activity.activity_date.desc()).offset(skip).limit(limit).all()
        
        return activities
        
    except Exception as e:
        logger.error(f"Error fetching activities: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch activities: {str(e)}")


@router.get("/{activity_id}", response_model=ActivityResponse)
async def get_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific activity by ID"""
    try:
        farmer_id = current_user.get("farmer_id")
        activity = db.query(Activity).filter(
            Activity.id == activity_id,
            Activity.farmer_id == farmer_id
        ).first()
        
        if not activity:
            raise HTTPException(status_code=404, detail="Activity not found")
        
        return activity
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching activity: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch activity: {str(e)}")


@router.put("/{activity_id}", response_model=ActivityResponse)
async def update_activity(
    activity_id: int,
    activity_update: ActivityUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Update an existing activity"""
    try:
        farmer_id = current_user.get("farmer_id")
        activity = db.query(Activity).filter(
            Activity.id == activity_id,
            Activity.farmer_id == farmer_id
        ).first()
        
        if not activity:
            raise HTTPException(status_code=404, detail="Activity not found")
        
        # Update fields
        if activity_update.activity_type is not None:
            activity.activity_type = activity_update.activity_type
        if activity_update.crop is not None:
            activity.crop = activity_update.crop
        if activity_update.activity_date is not None:
            activity.activity_date = activity_update.activity_date
        if activity_update.quantity is not None:
            activity.quantity = activity_update.quantity
        if activity_update.unit is not None:
            activity.unit = activity_update.unit
        if activity_update.notes is not None:
            activity.notes = activity_update.notes
        
        db.commit()
        db.refresh(activity)
        
        logger.info(f"Activity updated: {activity_id}")
        return activity
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating activity: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update activity: {str(e)}")


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Delete an activity"""
    try:
        farmer_id = current_user.get("farmer_id")
        activity = db.query(Activity).filter(
            Activity.id == activity_id,
            Activity.farmer_id == farmer_id
        ).first()
        
        if not activity:
            raise HTTPException(status_code=404, detail="Activity not found")
        
        db.delete(activity)
        db.commit()
        
        logger.info(f"Activity deleted: {activity_id}")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting activity: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete activity: {str(e)}")


@router.get("/stats/summary")
async def get_activity_stats(
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get activity statistics for the farmer"""
    try:
        farmer_id = current_user.get("farmer_id")
        cutoff_date = datetime.now() - timedelta(days=days)
        
        activities = db.query(Activity).filter(
            Activity.farmer_id == farmer_id,
            Activity.activity_date >= cutoff_date
        ).all()
        
        # Calculate stats
        stats = {
            "total_activities": len(activities),
            "by_type": {},
            "recent_crops": set()
        }
        
        for activity in activities:
            # Count by type
            activity_type = activity.activity_type
            stats["by_type"][activity_type] = stats["by_type"].get(activity_type, 0) + 1
            
            # Track crops
            if activity.crop:
                stats["recent_crops"].add(activity.crop)
        
        stats["recent_crops"] = list(stats["recent_crops"])
        
        return stats
        
    except Exception as e:
        logger.error(f"Error fetching stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch stats: {str(e)}")
