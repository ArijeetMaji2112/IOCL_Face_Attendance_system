from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from firebase_admin import firestore

router = APIRouter()
db = firestore.client()

class AttendanceRequest(BaseModel):
    user_id: str
    name: str 
    emp_id: str
    device_id: str = "webcam"
    latitude: float
    longitude: float
    timestamp: datetime = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.timestamp is None:
            self.timestamp = datetime.now()

@router.post("/mark")
async def mark_attendance_endpoint(req: AttendanceRequest):
    """
    Mark attendance for a user with location and details.
    """
    try:
        # Check if attendance already marked for today
        today_str = datetime.now().strftime("%Y-%m-%d")
        existing_docs = db.collection('attendance')\
            .where('user_id', '==', req.user_id)\
            .where('date', '==', today_str)\
            .limit(1)\
            .stream()
            
        if any(existing_docs):
            raise HTTPException(status_code=400, detail="Attendance already marked for today")

        doc_ref = db.collection('attendance').document()
        
        data = {
            "user_id": req.user_id,
            "name": req.name,
            "emp_id": req.emp_id,
            "device_id": req.device_id,
            "date": today_str,
            "time": datetime.now().strftime("%H:%M:%S"),
            "timestamp": firestore.SERVER_TIMESTAMP,
            "latitude": req.latitude,
            "longitude": req.longitude,
            "location": firestore.GeoPoint(req.latitude, req.longitude)
        }
        
        doc_ref.set(data)
        
        return {"status": "success", "message": f"Attendance marked for {req.name}", "id": doc_ref.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
