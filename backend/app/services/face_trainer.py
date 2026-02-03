import cv2
import numpy as np
import insightface
from insightface.utils import face_align
import logging
from firebase_admin import firestore
import base64

logger = logging.getLogger(__name__)

class FaceTrainer:
    def __init__(self):
        # Initialize InsightFace model
        # Reverting to 'buffalo_l' (ArcFace r50) for accuracy as requested
        providers = ['CPUExecutionProvider'] # Add CUDAExecutionProvider if GPU available
        self.app = insightface.app.FaceAnalysis(name='buffalo_l', providers=providers)
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        self.db = firestore.client()
        logger.info("FaceTrainer initialized with buffalo_s (Rapid Mode)")

    def process_training_images(self, user_id: str, images_b64: list[str]) -> bool:
        """
        Processes a list of base64 images, detects faces, averages the embeddings,
        and saves the result to Firestore.
        """
        embeddings = []
        
        for idx, img_b64 in enumerate(images_b64):
            try:
                # Decode Base64 to Image
                if "," in img_b64:
                    img_b64 = img_b64.split(",")[1]
                
                image_data = base64.b64decode(img_b64)
                nparr = np.frombuffer(image_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if img is None:
                    continue

                # InsightFace Inference
                faces = self.app.get(img)
                
                if len(faces) == 0:
                    logger.warning(f"No face detected in image {idx}")
                    continue
                
                # Assume largest face is the target
                # Sort by bounding box area (width * height)
                largest_face = sorted(faces, key=lambda x: (x.bbox[2]-x.bbox[0]) * (x.bbox[3]-x.bbox[1]), reverse=True)[0]
                
                if largest_face.embedding is not None:
                    embeddings.append(largest_face.embedding)
                    
            except Exception as e:
                logger.error(f"Error processing image {idx}: {e}")

        if not embeddings:
            logger.error(f"No valid embeddings extracted for user {user_id}")
            return False

        # Compute Average Embedding
        # Stack vertically then mean across axis 0
        embeddings_matrix = np.vstack(embeddings)
        avg_embedding = np.mean(embeddings_matrix, axis=0)
        
        # Normalize the average embedding (Important for Cosine Similarity)
        norm = np.linalg.norm(avg_embedding)
        if norm > 0:
            avg_embedding = avg_embedding / norm
            
        # Save to Firestore
        try:
            self.db.collection('users').document(user_id).update({
                "embedding": avg_embedding.tolist(),
                "is_trained": True,
                "trained_at": firestore.SERVER_TIMESTAMP,
                "training_samples": len(embeddings)
            })
            
            # Hot-Reload Matcher
            from app.services.face_matcher import matcher
            matcher.add_user(user_id, avg_embedding.tolist())
            
            logger.info(f"Successfully saved embedding for user {user_id} with {len(embeddings)} samples.")
            return True
        except Exception as e:
            logger.error(f"Failed to update user document {user_id}: {e}")
            return False

# Global Instance
face_trainer = FaceTrainer()
