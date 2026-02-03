
import sys
import os

# Ensure backend module can be imported
sys.path.append(os.getcwd())

import firebase_admin
from firebase_admin import credentials, firestore
from app.core.security import get_password_hash

# Initialize Firebase Logic
# We need to replicate main.py initialization or just point to the service account key directly
cred_path = "serviceAccountKey.json"
if not os.path.exists(cred_path):
    print(f"Error: {cred_path} not found.")
    sys.exit(1)

cred = credentials.Certificate(cred_path)
firebase_admin.initialize_app(cred)
db = firestore.client()

DEVICE_ID = "edge-device-01"
SECRET_KEY = "device-secret"

def register_device():
    print(f"Registering device: {DEVICE_ID}")
    
    # Check if exists
    doc_ref = db.collection('devices').document(DEVICE_ID)
    doc = doc_ref.get()
    
    if doc.exists:
        print(f"Device {DEVICE_ID} already exists. Updating credentials...")
    
    # Hash the secret
    print(f"Hashing secret: '{SECRET_KEY}' (Length: {len(SECRET_KEY)})")
    try:
        secret_hash = get_password_hash(SECRET_KEY)
    except Exception as e:
        print(f"Hashing failed: {e}")
        return
    
    data = {
        "device_id": DEVICE_ID,
        "secret_hash": secret_hash,
        "is_active": True,
        "name": "Main Entrance Camera",
        "location": "Lobby",
        "authorized": True
    }
    
    doc_ref.set(data, merge=True)
    print("Device registered successfully!")
    print(f"ID: {DEVICE_ID}")
    print(f"Secret: {SECRET_KEY}")

if __name__ == "__main__":
    register_device()
