import cv2
import asyncio
import threading
import time
import json
import sys
import os
import numpy as np
from collections import deque
from fastapi import WebSocket, WebSocketDisconnect

# Add edge folder to path to import existing modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../edge")))

from detector import FaceDetector
from tracker import FaceTracker
from embedder import FaceEmbedder
from anti_spoof import AntiSpoof

# Re-use the Fixed FaceState Logic from pipeline.py
RECOGNITION_COOLDOWN = 2.0

class FaceState:
    def __init__(self, track_id):
        self.track_id = track_id
        self.name = "Detecting..."
        self.status = "DETECTING" # DETECTING, IDENTIFYING, KNOWN, UNKNOWN
        self.color = (0, 255, 255) # Yellow
        self.last_recognition_time = 0
        self.bbox_buffer = deque(maxlen=5)
        self.last_seen = time.time() # Grace period tracking

    def update_bbox(self, bbox):
        self.bbox_buffer.append(bbox)
        self.last_seen = time.time()


    def get_smooth_bbox(self):
        if not self.bbox_buffer: return None
        return np.mean(np.array(self.bbox_buffer), axis=0).astype(int).tolist()

    def set_known(self, name):
        self.name = name
        self.status = "KNOWN"
        self.color = (34, 197, 94) # Green (Tailwind green-500)

    def set_unknown(self):
        self.name = "Unknown"
        self.status = "UNKNOWN"
        self.color = (239, 68, 68) # Red (Tailwind red-500)

    def needs_recognition(self):
        now = time.time()
        if self.status in ["DETECTING", "UNKNOWN"]:
             if now - self.last_recognition_time > RECOGNITION_COOLDOWN:
                 return True
        return False

class KioskService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(KioskService, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def initialize(self):
        if self.initialized: return
        
        print("🚀 Initializing Kiosk Service...")
        print("🚀 Initializing Kiosk Service...")
        # Use DirectShow (CAP_DSHOW) on Windows to avoid MSMF errors and reduce lag
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) 
        
        if not self.cap.isOpened():
             print("❌ FATAL: Could not open Camera (Index 0). Check if used by another app.")
        # Optimize Camera (720p is good balance)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)

        self.detector = FaceDetector()
        self.tracker = FaceTracker(max_age=60)
        self.embedder = FaceEmbedder(model_name='buffalo_l')
        # self.antispoof = AntiSpoof() # Optional if needed

        self.face_states = {}
        self.recognition_queue = asyncio.Queue()
        self.active_websockets = [] # List of WebSocket
        
        self.latest_frame_bytes = None
        self.lock = threading.Lock()
        
        self.running = True
        self.thread = threading.Thread(target=self._video_loop, daemon=True)
        self.thread.start()
        
        # Start Async Worker in current event loop if possible, or we need to manage it.
        # Since this service is imported in main, we can relying on FastAPI event loop
        # But for safety, we'll expose a method to start the worker.
        self.initialized = True
        self.frame_count = 0

    async def start_recognition_worker(self):
        print("🧠 Kiosk Recognition Worker Started")
        import aiohttp
        from app.core.config import settings
        
        # Internal Service Import
        from app.services.face_matcher import FaceMatcher
        matcher = FaceMatcher() 
        
        while self.running:
            item = await self.recognition_queue.get()
            track_id = item['track_id']
            embedding = item['embedding']
            
            try:
                # Direct Service Call
                result = await matcher.match_face(embedding)
                
                if track_id in self.face_states:
                    state = self.face_states[track_id]
                    state.last_recognition_time = time.time()
                    
                    if result['status'] == 'known':
                       state.set_known(result['name'])
                    else:
                        state.set_unknown()
                    
                    # BROADCAST RECOGNITION EVENT
                    msg = {
                        "type": "RECOGNITION",
                        "face_id": track_id,
                        "name": state.name,
                        "status": state.status,
                        "color": state.color
                    }
                    await self.broadcast(msg)
                    
            except Exception as e:
                print(f"Recog Error: {e}")
            finally:
                self.recognition_queue.task_done()

    async def broadcast(self, message: dict):
        if not self.active_websockets: return
        json_msg = json.dumps(message)
        for ws in self.active_websockets:
            try:
                await ws.send_text(json_msg)
            except:
                pass

    def _video_loop(self):
        print("📷 Kiosk Video Loop Started")
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.1)
                continue
                
            # 1. Detect
            self.frame_count += 1
            if self.frame_count % 10 == 0:
                detections = self.detector.detect(frame)
            else:
                detections = []

            # 2. Track
            tracker_inputs = [d[:5] for d in detections]
            tracks = self.tracker.update(tracker_inputs, frame)
            
            # 3. Update State
            current_track_ids = []
            
            for track_id, ltrb in tracks:
                current_track_ids.append(track_id)
                if track_id not in self.face_states:
                    self.face_states[track_id] = FaceState(track_id)
                
                state = self.face_states[track_id]
                state.update_bbox(ltrb)
                
                # Recognition Trigger
                if state.needs_recognition():
                    # Find kpts
                    cx, cy = (ltrb[0]+ltrb[2])/2, (ltrb[1]+ltrb[3])/2
                    best_det = None
                    min_dist = 100
                    for det in detections:
                        dcx, dcy = (det[0]+det[2])/2, (det[1]+det[3])/2
                        dist = ((cx-dcx)**2 + (cy-dcy)**2)**0.5
                        if dist < min_dist:
                            min_dist = dist
                            best_det = det
                    
                    if best_det:
                        kpts = best_det[5]
                        emb = self.embedder.get_embedding(frame, kpts)
                        if emb:
                            state.status = "IDENTIFYING"
                            # We can't await here (sync thread), so we use a thread-safe put?
                            # asyncio.Queue is not thread-safe for threads -> async.
                            # We need run_coroutine_threadsafe if we want to push to async queue.
                            # OR use a normal Queue and let the async worker poll it.
                            # BUT, since we are inside FastAPI, we can use the loop.
                            try:
                                loop = asyncio.get_event_loop()
                                # unexpected: getting loop in thread might fail.
                                # Simplest: Use a global thread-safe queue or just fire-and-forget?
                                # Let's use `call_soon_threadsafe`
                                loop.call_soon_threadsafe(self.recognition_queue.put_nowait, {
                                    'track_id': track_id, 'embedding': emb
                                })
                            except:
                                # Fallback if loop logic fails
                                pass
            
            # Prune with Grace Period (0.5s)
            now = time.time()
            for tid in list(self.face_states.keys()):
                if tid not in current_track_ids:
                    if now - self.face_states[tid].last_seen > 0.5:
                        del self.face_states[tid]

            # 4. Encode Frame (MJPEG)
            # Resize for bandwidth if needed, but User wants High Quality.
            # 720p JPEG is heavy. 50% scale is better for smoother stream.
            _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            self.latest_frame_bytes = buffer.tobytes()

            # 5. Broadcast TRACKING Data (Every Frame)
            # Format: { faces: [ { id, bbox } ] }
            tracking_data = []
            for tid, state in self.face_states.items():
                tracking_data.append({
                    "id": tid,
                    "bbox": state.get_smooth_bbox() # [x1, y1, x2, y2]
                })
            
            if self.active_websockets and tracking_data:
                msg = {"type": "TRACKING", "faces": tracking_data}
                # Thread -> Async Bridge
                try:
                    loop = asyncio.get_event_loop()
                    loop.call_soon_threadsafe(
                        asyncio.create_task, self.broadcast(msg)
                    )
                except:
                    pass
            
            time.sleep(0.01) # Cap at ~60-90 FPS loop

    def generate_frames(self):
        while True:
            if self.latest_frame_bytes:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + self.latest_frame_bytes + b'\r\n')
            time.sleep(0.033) # 30 FPS Stream

    async def connect_ws(self, websocket: WebSocket):
        await websocket.accept()
        self.active_websockets.append(websocket)
        try:
            while True:
                await websocket.receive_text() # Keep alive
        except WebSocketDisconnect:
            self.active_websockets.remove(websocket)

kiosk_service = KioskService()
