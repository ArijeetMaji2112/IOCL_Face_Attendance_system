import logging
import numpy as np
from typing import List, Tuple, Optional
from firebase_admin import firestore
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class FaceMatcher:
    def __init__(self):
        self.known_embeddings = [] # List of numpy arrays
        self.known_ids = [] # List of user_ids
        self.known_names = {} # Map user_id -> name
        self.known_emp_ids = {} # Map user_id -> emp_id
        self.threshold = 0.42
        self.last_updated = None
        self._load_data()

    def _load_data(self):
        """
        Loads face embeddings from Firestore.
        """
        logger.info("Loading face embeddings from Firestore...")
        try:
            db = firestore.client()
            users_ref = db.collection('users').stream()
            
            embeddings = []
            ids = []
            
            for doc in users_ref:
                data = doc.to_dict()
                if 'embedding' in data and data['embedding']:
                    # Assuming embedding is stored as a list of floats
                    emb = np.array(data['embedding'], dtype=np.float32)
                    embeddings.append(emb)
                    ids.append(doc.id)
                    # Load name or default to 'Employee'
                    self.known_names[doc.id] = data.get('name', 'Employee')
                    self.known_emp_ids[doc.id] = data.get('emp_id', 'N/A')
            
            if embeddings:
                self.known_embeddings = np.array(embeddings)
                self.known_ids = ids
            
            logger.info(f"Loaded {len(self.known_ids)} users into memory.")
        except Exception as e:
            logger.error(f"Error loading embeddings: {e}")

    def match_face(self, target_embedding: List[float]) -> dict:
        """
        Finds the closest match for the given embedding.
        Returns: Dict with user_id, name, distance, status
        """
        if len(self.known_embeddings) == 0:
            return {'status': 'unknown', 'distance': 1.0}

        target = np.array(target_embedding, dtype=np.float32).reshape(1, -1)
        
        # Calculate Cosine Similarity: range [-1, 1]
        similarities = cosine_similarity(target, self.known_embeddings)[0]
        
        # Determine best match
        best_idx = np.argmax(similarities)
        best_similarity = similarities[best_idx]
        
        distance = 1 - best_similarity
        
        if distance <= self.threshold:
            uid = self.known_ids[best_idx]
            name = self.known_names.get(uid, "Unknown")
            emp_id = self.known_emp_ids.get(uid, "N/A")
            return {
                'status': 'known',
                'user_id': uid,
                'name': name,
                'emp_id': emp_id,
                'distance': float(distance)
            }
        
        return {'status': 'unknown', 'distance': float(distance)}

    def add_user(self, user_id: str, name: str, emp_id: str, embedding: List[float]):
        """
        Dynamically adds a new user to the in-memory store.
        """
        emb_array = np.array(embedding, dtype=np.float32)
        
        if len(self.known_embeddings) == 0:
            self.known_embeddings = np.array([emb_array])
            self.known_ids = [user_id]
        else:
            self.known_embeddings = np.vstack([self.known_embeddings, emb_array])
            self.known_ids.append(user_id)
        
        self.known_names[user_id] = name
        self.known_emp_ids[user_id] = emp_id
        
        logger.info(f"Dynamically added user {user_id} ({name}) to Matcher.")

# Global Instance
matcher = FaceMatcher()
