import logging
from datetime import datetime, time
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

logger = logging.getLogger(__name__)

class AttendanceService:
    def __init__(self):
        self.db = firestore.client()
        self.collection = self.db.collection('attendance')
        self.cooldown_minutes = 5 # Minimum time between check-in and check-out updates

    async def mark_attendance(self, user_id: str, device_id: str, timestamp: datetime) -> dict:
        """
        Marks attendance idempotently.
        - First punch of the day: Check-In.
        - Subsequent punches: Update Check-Out (if outside cooldown).
        """
        date_str = timestamp.strftime('%Y-%m-%d')
        
        # doc_id: "userid_date" ensures uniqueness per user per day
        doc_id = f"{user_id}_{date_str}"
        doc_ref = self.collection.document(doc_id)
        
        # Transactional update
        transaction = self.db.transaction()
        return self._mark_attendance_transaction(transaction, doc_ref, user_id, device_id, timestamp, date_str)

    @firestore.transactional
    def _mark_attendance_transaction(self, transaction, doc_ref, user_id, device_id, timestamp, date_str):
        snapshot = doc_ref.get(transaction=transaction)
        
        if not snapshot.exists:
            # New record: Check-In
            data = {
                "user_id": user_id,
                "date": date_str,
                "check_in": timestamp,
                "check_out": None,
                "device_id": device_id, # capturing device of check-in
                "status": "PRESENT"
            }
            transaction.set(doc_ref, data)
            return {"status": "CHECK_IN", "time": timestamp}
        
        existing_data = snapshot.to_dict()
        last_punch = existing_data.get('check_out') or existing_data.get('check_in')
        
        # Cooldown check
        # Note: timestamp is timezone aware or naive. Firestore returns timezone aware (usually UTC).
        # We need to ensure we compare correctly. 
        # Assuming input 'timestamp' is properly localized or UTC.
        
        # Simple cooldown logic:
        # If timestamp > last_punch + 5 mins, update check_out
        
        if last_punch:
            # Ensure naive/aware compatibility
            if last_punch.tzinfo is None and timestamp.tzinfo:
                 last_punch = last_punch.replace(tzinfo=timestamp.tzinfo)
            
            delta = timestamp - last_punch
            if delta.total_seconds() < (self.cooldown_minutes * 60):
                return {"status": "IGNORED_COOLDOWN", "time": last_punch, "message": "Too soon to update"}
            
        transaction.update(doc_ref, {"check_out": timestamp})
        return {"status": "CHECK_OUT", "time": timestamp}

attendance_service = AttendanceService()
