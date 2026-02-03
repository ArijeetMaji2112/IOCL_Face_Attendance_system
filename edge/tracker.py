from deep_sort_realtime.deepsort_tracker import DeepSort

class FaceTracker:
    def __init__(self, max_age=30):
        # max_age: number of frames to keep track of lost object
        self.tracker = DeepSort(max_age=max_age)

    def update(self, detections, frame):
        """
        Update tracker with new detections.
        Args:
            detections: List of [x1, y1, x2, y2, score]
            frame: existing frame (needed for embedder inside DeepSORT if features not provided)
        Returns:
            tracks: List of (track_id, [x1, y1, x2, y2], state)
        """
        # DeepSort expects ([left, top, w, h], confidence, class_name)
        formatted_detections = []
        for det in detections:
            x1, y1, x2, y2, conf = det
            w = x2 - x1
            h = y2 - y1
            formatted_detections.append(([x1, y1, w, h], conf, 'face'))
            
        tracks = self.tracker.update_tracks(formatted_detections, frame=frame)
        
        results = []
        for track in tracks:
            if not track.is_confirmed():
                continue
            
            track_id = track.track_id
            ltrb = track.to_ltrb() # x1, y1, x2, y2
            results.append((track_id, ltrb))
            
        return results
