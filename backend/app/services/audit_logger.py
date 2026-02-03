import logging
from datetime import datetime
from firebase_admin import firestore
from app.api import auth

logger = logging.getLogger(__name__)

class AuditLogger:
    def __init__(self):
        self.db = firestore.client()
        self.collection = self.db.collection('audit_logs')

    def log_event(self, action: str, performed_by: str, target: str, details: dict = None):
        """
        Logs an immutable audit event.
        """
        event = {
            "timestamp": datetime.utcnow(),
            "action": action,
            "performed_by": performed_by,
            "target": target,
            "details": details or {}
        }
        
        # Add to Firestore. Rules should prevent updates/deletes.
        try:
            self.collection.add(event)
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")

audit_logger = AuditLogger()
