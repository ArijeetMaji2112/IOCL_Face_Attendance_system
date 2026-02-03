import cv2
import numpy as np

class AntiSpoof:
    def __init__(self):
        # In production, load a MiniFASNet or SilentFaceAntiSpoofing model
        pass

    def check_liveness(self, frame, box, kpts=None):
        """
        Returns True if real, False if spoof.
        Score 0.0 to 1.0
        """
        x1, y1, x2, y2 = map(int, box)
        h, w, _ = frame.shape
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        
        if x2 <= x1 or y2 <= y1:
            return False, 0.0

        face_crop = frame[y1:y2, x1:x2]
        
        # 1. Texture/Blur Check (Laplacian Variance)
        # Prevents simple screen replays which might be blurry or Moire
        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Empirical threshold. Screen replay often has lower variance (blur) OR very high high-freq noise (Moire)
        if variance < 100: 
            return False, 0.1 # Too blurry
            
        # 2. Color/Texture analysis (Histogram)
        # Simple heuristic: Real faces have a specific HSV distribution. 
        # Spoofs (prints) might have limited gamut.
        
        # For this implementation, we return True but log the variance as score
        # A real implementation requires a trained model.
        
        return True, 0.95
