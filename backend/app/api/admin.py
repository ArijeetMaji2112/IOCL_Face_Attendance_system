from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException
from firebase_admin import firestore
from app.api import auth
from app.core import security
from app.services.audit_logger import audit_logger

from pydantic import BaseModel
from firebase_admin import auth as firebase_auth

router = APIRouter()
db = firestore.client()

class CreateUserRequest(BaseModel):
    email: str
    password: str
    role: str = "user" # 'user' or 'admin'
    name: str
    designation: str
    emp_id: str

@router.post("/users")
async def create_user(
    user_data: CreateUserRequest,
    current_user: dict = Depends(security.verify_firebase_token)
):
    """
    Create a new user in Firebase Auth and Firestore.
    """
    try:
        # 1. Create in Firebase Auth
        user = firebase_auth.create_user(
            email=user_data.email,
            password=user_data.password,
            display_name=user_data.name
        )
        
        # 2. Store internal metadata in Firestore
        user_doc = {
            "email": user_data.email,
            "role": user_data.role,
            "name": user_data.name,
            "designation": user_data.designation,
            "emp_id": user_data.emp_id,
            "created_at": firestore.SERVER_TIMESTAMP,
            "uid": user.uid,
            "disabled": False,
            "embedding": [] # Placeholder for face embedding
        }
        db.collection('users').document(user.uid).set(user_doc)
        
        return {"uid": user.uid, "email": user.email, "message": "User created successfully"}

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create user: {str(e)}")

@router.get("/users")
async def list_users(
    skip: int = 0, 
    limit: int = 100, 
    current_user: dict = Depends(security.verify_firebase_token)
):
    """
    List registered users.
    """
    users_ref = db.collection('users').offset(skip).limit(limit)
    docs = users_ref.stream()
    users = [{"id": doc.id, **doc.to_dict()} for doc in docs]
    return users

@router.get("/attendance")
async def get_attendance_report(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    user_id: Optional[str] = None,
    current_user: dict = Depends(security.verify_firebase_token)
):
    """
    Get attendance records for a date range.
    """
    # Note: Querying by date string range works if stored as string YYYY-MM-DD
    # or timestamp. Our attendance logic uses doc_id "userid_date".
    # We can query 'attendance' collection where 'date' >= start_date...
    
    collection = db.collection('attendance')
    query = collection.where(filter=firestore.FieldFilter('date', '>=', start_date))\
                      .where(filter=firestore.FieldFilter('date', '<=', end_date))
    
    if user_id:
        query = query.where(filter=firestore.FieldFilter('user_id', '==', user_id))
        
    docs = query.stream()
    return [{"id": doc.id, **doc.to_dict()} for doc in docs]

from app.services.face_trainer import face_trainer

class TrainUserRequest(BaseModel):
    images: List[str] # List of Base64 strings

@router.post("/train/{user_id}")
async def train_user(
    user_id: str,
    training_data: TrainUserRequest,
    current_user: dict = Depends(security.verify_firebase_token)
):
    """
    Train the model for a specific user using captured images.
    """
    if len(training_data.images) < 5:
        raise HTTPException(status_code=400, detail="At least 5 images required for training")
        
    success = face_trainer.process_training_images(user_id, training_data.images)
    
    if not success:
        raise HTTPException(status_code=500, detail="Training failed. Ensure faces are visible.")
        
    return {"message": "Training completed successfully", "user_id": user_id}

@router.post("/audit-test")
async def create_audit_log(
    action: str, 
    target: str,
    current_user: dict = Depends(security.verify_firebase_token)
):
    """
    Manually trigger an audit log (for testing).
    """
    audit_logger.log_event(
        action=action, 
        performed_by=current_user['uid'], 
        target=target
    )
    return {"status": "logged"}
