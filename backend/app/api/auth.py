from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from firebase_admin import firestore
from app.core import security
from app.core.config import settings
from app.models.auth import Token, DeviceLogin

router = APIRouter()

@router.post("/device/login", response_model=Token)
async def login_device(login_data: DeviceLogin):
    """
    Authenticate an edge device using Device ID and Secret Key.
    Checks credentials against Firestore 'devices' collection.
    """
    db = firestore.client()
    doc_ref = db.collection('devices').document(login_data.device_id)
    doc = doc_ref.get()

    if not doc.exists:
        # For security, don't reveal if ID exists or not, but for now we return generic
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials",
        )
    
    device_data = doc.to_dict()
    # verify secret
    # In production, secret should be hashed. Assuming hashed in DB or comparing plain for now if setup simplicity required.
    # We will use security.verify_password assuming stored hash.
    if not security.verify_password(login_data.secret_key, device_data.get('secret_hash', '')):
         raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device credentials",
        )
         
    if not device_data.get('is_active', True):
        raise HTTPException(status_code=400, detail="Device is inactive")

    access_token_expires = timedelta(minutes=settings.DEVICE_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        subject=login_data.device_id, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me")
async def read_users_me(current_user: dict = Depends(security.verify_firebase_token)):
    """
    Test endpoint to verify Firebase Token.
    """
    return {"uid": current_user['uid'], "email": current_user.get('email')}
