import cv2
import numpy as np
from ultralytics import YOLO

class FaceDetector:
    def __init__(self, model_path: str = None, conf_threshold: float = 0.5):
        if model_path is None:
            import os
            model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yolov8n-face.pt")
        # Note: User needs to download yolov8n-face.pt or use a standard yolo model trained on faces
        self.model = YOLO(model_path) 
        self.conf_threshold = conf_threshold

    def detect(self, frame):
        """
        Detects faces in the frame.
        Returns: 
            detections: List of [x1, y1, x2, y2, score, kpts]
        """
        results = self.model(frame, verbose=False, conf=self.conf_threshold)
        final_detections = []
        
        # Check if any detection
        if not results:
            return []

        result = results[0]
        if result.boxes is None or len(result.boxes) == 0:
            return []
            
        has_kpts = result.keypoints is not None
        
        boxes_array = result.boxes.data.cpu().numpy() # [N, 6] (xyxy, conf, cls) or similar
        # Ensure boxes_array is what we expect. Standard is: x1, y1, x2, y2, conf, cls
        # result.boxes.xyxy gives [N, 4], result.boxes.conf gives [N]
        
        boxes = result.boxes.xyxy.cpu().numpy()
        confs = result.boxes.conf.cpu().numpy()
        
        kpts_array = None
        if has_kpts:
            kpts_array = result.keypoints.data.cpu().numpy() # [N, 5, 2] usually
            
        for i, box in enumerate(boxes):
            x1, y1, x2, y2 = box
            score = confs[i]
            kpts = kpts_array[i].tolist() if has_kpts else []
            final_detections.append([x1, y1, x2, y2, score, kpts])

        return final_detections
