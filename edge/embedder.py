import cv2
import numpy as np
import insightface
from insightface.app import FaceAnalysis
from insightface.utils import face_align
from insightface.app.common import Face

class FaceEmbedder:
    def __init__(self, model_name: str = 'buffalo_l'):
        # Use FaceAnalysis to automatically handle model downloading and loading
        # using 'buffalo_l' (lighter but accurate enough) or 'buffalo_s'
        self.app = FaceAnalysis(name=model_name, providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])
        
        # Prepare the app. We specify det_size but we won't use the detector here.
        # We only need the recognition model.
        # ctx_id=0 for GPU, -1 for CPU
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        
        # Extract the recognition model
        # The 'models' dictionary usually contains 'detection', 'genderage', 'recognition'
        # Check available models
        self.model = self.app.models.get('recognition')
        if not self.model:
            # Fallback search if key is different
            for model in self.app.models.values():
                if hasattr(model, 'input_shape') and model.input_shape[1] == 112: # Standard ArcFace input
                    self.model = model
                    break
        
        if not self.model:
            raise RuntimeError("Could not load recognition model from FaceAnalysis")

    def get_embedding(self, frame, kpts):
        """
        Aligns face using keypoints and extracts embedding.
        Args:
            frame: Full image
            kpts: 5 landmarks [[x,y], ...]
        Returns:
            embedding: 512-D list or None if alignment fails
        """
        if not kpts or len(kpts) < 5:
            return None
            
        # Convert kpts to required format (5x2)
        landmarks = np.array(kpts, dtype=np.float32)
        if landmarks.shape[1] == 3: # Handle x,y,conf
            landmarks = landmarks[:, :2]
            
        # Create a Face object with keypoints
        face = Face(kps=landmarks)
        
        try:
            # The recognition model's .get() method expects the full frame and a Face object.
            # It performs alignment internally using the 'kps' in the Face object.
            self.model.get(frame, face)
            
            if face.embedding is not None:
                return face.embedding.flatten().tolist()
            return None
            
        except Exception as e:
            print(f"Embedding error: {e}")
            return None

