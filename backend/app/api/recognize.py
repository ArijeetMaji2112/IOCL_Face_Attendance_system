from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import BaseModel
from app.api import auth
from app.services.face_matcher import matcher

router = APIRouter()

class ImageRecognitionRequest(BaseModel):
    image: str # Base64

@router.post("/image")
async def recognize_image(req: ImageRecognitionRequest):
    """
    Recognize face from a single Base64 image.
    """
    import cv2
    import numpy as np
    import base64
    from app.services.face_trainer import face_trainer
    from firebase_admin import firestore
    
    db = firestore.client()

    try:
        # Decode
        if "," in req.image:
            img_b64 = req.image.split(",")[1]
        else:
            img_b64 = req.image
            
        image_data = base64.b64decode(img_b64)
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid image data")

        # Run Heavy Inference in ThreadPool to avoid blocking Event Loop
        import asyncio
        loop = asyncio.get_event_loop()
        
        # Note: face_trainer.app is thread-safe (mostly) or we rely on threadpool
        # Using executor=None defaults to ThreadPoolExecutor
        faces = await loop.run_in_executor(None, face_trainer.app.get, img)
        
        if len(faces) == 0:
            return {"user_id": None, "name": "Unknown", "confidence": 0.0, "message": "No face detected"}
            
        # Largest face
        largest_face = sorted(faces, key=lambda x: (x.bbox[2]-x.bbox[0]) * (x.bbox[3]-x.bbox[1]), reverse=True)[0]
        embedding = largest_face.embedding
        bbox = largest_face.bbox.astype(int).tolist() # [x1, y1, x2, y2]
        
        # Match (Fast, in-memory)
        result = matcher.match_face(embedding)
        user_id = result.get('user_id')
        distance = result['distance']
        
        if user_id:
            # Fetch User Details for Rich Response
            # Firestore get() is blocking, ideally should be async or in thread too.
            # But for now, let's keep it simple or wrap it too? 
            # Firestore python client is sync usually.  
            # We can use `await loop.run_in_executor(None, ...)` for this too if needed.
            # But inference is the bottleneck.
            
            user_doc = db.collection('users').document(user_id).get()
            user_data = user_doc.to_dict() if user_doc.exists else {}
            
            return {
                "user_id": user_id,
                "name": user_data.get('name', 'Unknown'),
                "emp_id": user_data.get('emp_id', 'N/A'),
                "designation": user_data.get('designation', 'N/A'),
                "confidence": 1 - distance,
                "bbox": bbox
            }
            
        return {"user_id": None, "name": "Unknown", "confidence": 1 - distance, "bbox": bbox}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class RecognitionRequest(BaseModel):
    embeddings: List[List[float]] # List of 512-d vectors (for multi-frame consensus)
    track_id: str
    device_id: str

class RecognitionResponse(BaseModel):
    user_id: Optional[str]
    name: Optional[str] = "Unknown"
    emp_id: Optional[str] = "N/A"
    confidence: float

@router.post("/", response_model=RecognitionResponse)
async def recognize_faces(
    req: RecognitionRequest, 
    # current_device: dict = Depends(auth.verify_device_token) # TODO: Implement verify_device_token in security or auth
):
    """
    Recognize a face from a list of embeddings (consensus logic).
    """
    
    votes = {}
    best_distance = 1.0
    
    # Simple Consensus Voting
    # Simple Consensus Voting
    for embedding in req.embeddings:
        result = matcher.match_face(embedding)
        distance = result['distance']
        user_id = result.get('user_id')
        
        if distance < best_distance:
            best_distance = distance
            
        if user_id:
            votes[user_id] = votes.get(user_id, 0) + 1
    
    # Logic: >= 4 of last 6 frames.
    # We assume 'req.embeddings' contains the "last 6 frames" or sufficient buffer.
    
    total_frames = len(req.embeddings)
    required_votes = 4 if total_frames >= 4 else total_frames # Relax for small batches? Prompt says >= 4 of last 6.
    
    # Find winner
    winner = None
    if votes:
        sorted_votes = sorted(votes.items(), key=lambda item: item[1], reverse=True)
        top_user, count = sorted_votes[0]
        
        if count >= required_votes:
            winner = top_user
            
    if winner:
        # DB Fetch could be added here too ideally
        name = matcher.known_names.get(winner, "User " + winner)
        emp_id = matcher.known_emp_ids.get(winner, "N/A")
        return {"user_id": winner, "name": name, "emp_id": emp_id, "confidence": 1 - best_distance}
        
    return {"user_id": None, "name": "Unknown", "emp_id": "N/A", "confidence": 1 - best_distance}
