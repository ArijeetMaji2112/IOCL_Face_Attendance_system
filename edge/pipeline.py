import cv2
import asyncio
import aiohttp
import time
import numpy as np
from aiohttp import web
from collections import deque
from datetime import datetime, timezone
from detector import FaceDetector
from tracker import FaceTracker
from embedder import FaceEmbedder
from anti_spoof import AntiSpoof
import json

# Config
API_URL = "http://localhost:8000/api/v1"
DEVICE_ID = "edge-device-01"
SECRET_KEY = "device-secret"
CONFIDENCE_THRESHOLD = 0.45
RECOGNITION_COOLDOWN = 1.0
EDGE_PORT = 5000
DEVICE_LAT = 0.0
DEVICE_LNG = 0.0

def calculate_iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interArea = max(0, xB - xA) * max(0, yB - yA)
    boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

    if float(boxAArea + boxBArea - interArea) == 0: return 0
    return interArea / float(boxAArea + boxBArea - interArea)

class FaceState:
    def __init__(self, track_id):
        self.track_id = track_id
        self.name = "Detecting..."
        self.status = "DETECTING"
        self.color = (0, 255, 255)
        self.last_recognition_time = 0
        self.bbox_buffer = deque(maxlen=5)
        self.last_seen = time.time()
        self.is_recognition_inflight = False

    def update_bbox(self, bbox):
        self.bbox_buffer.append(bbox)
        self.last_seen = time.time()
        
    def get_smooth_bbox(self):
        if not self.bbox_buffer: return None
        avg = np.mean(np.array(self.bbox_buffer), axis=0)
        return avg.astype(int)

    def set_known(self, name):
        self.name = name
        self.status = "KNOWN"
        self.color = (0, 255, 0)

    def set_unknown(self):
        self.name = "Unknown"
        self.status = "UNKNOWN"
        self.color = (0, 0, 255)

    def needs_recognition(self):
        if self.status in ["DETECTING", "UNKNOWN", "IDENTIFYING"]:
             if time.time() - self.last_recognition_time > RECOGNITION_COOLDOWN:
                 return True
        return False

class AttendanceKiosk:
    def __init__(self, source=0):
        # AI Models
        self.detector = FaceDetector()
        self.tracker = FaceTracker(max_age=60)
        self.embedder = FaceEmbedder()
        self.antispoof = AntiSpoof()

        # State
        self.face_states = {}
        self.recognition_queue = asyncio.Queue()
        self.running = True
        self.jwt_token = None
        self.recognition_task = None
        
        # Web Server State
        self.latest_frame = None
        self.connected_websockets = set()
        
        # Hardware
        # Use CAP_DSHOW for Windows
        self.cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)

    async def authenticate(self):
        async with aiohttp.ClientSession() as session:
            try:
                payload = {"device_id": DEVICE_ID, "secret_key": SECRET_KEY}
                async with session.post(f"{API_URL}/auth/device/login", json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.jwt_token = data['access_token']
                        print("✅ Device Authenticated")
                    else:
                        print(f"❌ Auth Failed: {await resp.text()}")
            except Exception as e:
                print(f"⚠️ Auth Connection Error: {e}")

    async def recognition_worker(self):
        print("🧠 Recognition Worker Started")
        async with aiohttp.ClientSession() as session:
            while self.running:
                item = await self.recognition_queue.get()
                track_id, embedding = item['track_id'], item['embedding']
                
                try:
                    if track_id not in self.face_states or not self.jwt_token:
                         self.recognition_queue.task_done()
                         continue
                    
                    state = self.face_states[track_id]
                    headers = {"Authorization": f"Bearer {self.jwt_token}"}
                    embedding_list = embedding.tolist() if isinstance(embedding, np.ndarray) else embedding
                    
                    payload = {
                        "embeddings": [embedding_list],
                        "track_id": str(track_id),
                        "device_id": DEVICE_ID
                    }
                    async with session.post(f"{API_URL}/recognize", json=payload, headers=headers) as resp:
                         if resp.status == 200:
                            result = await resp.json()
                            user_id = result.get("user_id")
                            name = result.get("name", "Unknown")
                            emp_id = result.get("emp_id", "N/A")
                            
                            confidence = result.get("confidence", 0)
                            
                            if user_id and confidence >= CONFIDENCE_THRESHOLD:
                                state.set_known(name)
                                asyncio.create_task(self.broadcast({
                                    "type": "RECOGNITION", "face_id": track_id, "name": name, "status": "KNOWN", "color": [0, 255, 0]
                                }))
                                asyncio.create_task(self.mark_attendance(session, headers, user_id, name, emp_id))
                            else:
                                state.set_unknown()
                                asyncio.create_task(self.broadcast({
                                    "type": "RECOGNITION", "face_id": track_id, "name": "Unknown", "status": "UNKNOWN", "color": [0, 0, 255]
                                }))
                         else:
                             print(f"❌ Recog API Error: {resp.status}")

                except Exception as e:
                    print(f"⚠️ Recognition Worker Error: {e}")
                finally:
                    if track_id in self.face_states:
                        state = self.face_states[track_id]
                        state.last_recognition_time = time.time()
                        if state.status == "IDENTIFYING":
                            state.set_unknown()
                    self.recognition_queue.task_done()

    async def mark_attendance(self, session, headers, user_id, name, emp_id):
        try:
            payload = {
                "user_id": user_id,
                "name": name,
                "emp_id": emp_id,
                "device_id": DEVICE_ID,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "latitude": DEVICE_LAT,
                "longitude": DEVICE_LNG
            }
            async with session.post(f"{API_URL}/attendance/mark", json=payload, headers=headers) as resp:
                await resp.json()
        except: pass

    async def broadcast(self, msg):
        for ws in list(self.connected_websockets):
            try: await ws.send_json(msg)
            except: self.connected_websockets.discard(ws)

    # --- Web Server Endpoints ---
    async def handle_video(self, request):
        resp = web.StreamResponse(status=200, reason='OK', headers={
            'Content-Type': 'multipart/x-mixed-replace; boundary=frame'
        })
        await resp.prepare(request)
        while self.running:
            if self.latest_frame is not None:
                # Optimization: Resize to 640x360 for smoother streaming
                # This drastically reduces bandwidth and lag without affecting core detection
                try:
                    small_frame = cv2.resize(self.latest_frame, (640, 360))
                    ret, buffer = cv2.imencode('.jpg', small_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
                    if ret:
                        await resp.write(b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
                except: pass
            await asyncio.sleep(0.04) # Cap web stream at 25 FPS to save resources
        return resp

    async def handle_ws(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self.connected_websockets.add(ws)
        try:
            async for msg in ws: pass
        finally:
            self.connected_websockets.discard(ws)
        return ws

    def draw_ui(self, frame):
        for track_id, state in list(self.face_states.items()):
            bbox = state.get_smooth_bbox()
            if bbox is None: continue
            
            x1, y1, x2, y2 = bbox
            color = state.color
            
            l, t = 30, 2
            cv2.line(frame, (x1, y1), (x1 + l, y1), color, t+2)
            cv2.line(frame, (x1, y1), (x1, y1 + l), color, t+2)
            cv2.line(frame, (x2, y1), (x2 - l, y1), color, t+2)
            cv2.line(frame, (x2, y1), (x2, y1 + l), color, t+2)
            cv2.line(frame, (x1, y2), (x1 + l, y2), color, t+2)
            cv2.line(frame, (x1, y2), (x1, y2 - l), color, t+2)
            cv2.line(frame, (x2, y2), (x2 - l, y2), color, t+2)
            cv2.line(frame, (x2, y2), (x2, y2 - l), color, t+2)
            
            t_size = cv2.getTextSize(state.name, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
            cv2.rectangle(frame, (x1, y1 - 30), (x1 + t_size[0] + 10, y1), color, -1)
            cv2.putText(frame, state.name, (x1 + 5, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    async def run(self):
        await self.authenticate()
        self.recognition_task = asyncio.create_task(self.recognition_worker())
        
        # Setup Edge Server
        app = web.Application()
        app.router.add_get('/video', self.handle_video)
        app.router.add_get('/ws', self.handle_ws)
        
        # Add CORS for Frontend
        import aiohttp_cors
        cors = aiohttp_cors.setup(app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True, expose_headers="*", allow_headers="*",
            )
        })
        for route in list(app.router.routes()): cors.add(route)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', EDGE_PORT)
        await site.start()
        print(f"🚀 Edge Server running on http://localhost:{EDGE_PORT}")

        print("📷 Camera Loop Started. Press 'q' to exit.")
        while self.running:
            ret, frame = self.cap.read()
            if not ret: break
            
            # Processing
            detections = self.detector.detect(frame)
            tracker_inputs = [d[:5] for d in detections]
            tracks = self.tracker.update(tracker_inputs, frame)
            
            active_ids = []
            tracking_update = []
            
            for track_id, ltrb in tracks:
                active_ids.append(track_id)
                if track_id not in self.face_states: self.face_states[track_id] = FaceState(track_id)
                
                state = self.face_states[track_id]
                state.update_bbox(ltrb)
                
                tracking_update.append({"id": track_id, "bbox": ltrb.tolist()})

                if state.needs_recognition():
                    track_box = ltrb
                    best_det, max_iou = None, 0.0
                    for det in detections:
                        iou = calculate_iou(track_box, det[:4])
                        if iou > max_iou: max_iou, best_det = iou, det
                    
                    if best_det is not None and max_iou > 0.15:
                        embedding = self.embedder.get_embedding(frame, best_det[5])
                        if embedding is not None and len(embedding) == 512:
                            state.status = "IDENTIFYING"
                            state.is_recognition_inflight = True
                            await self.recognition_queue.put({'track_id': track_id, 'embedding': embedding})

            # Broadcast Tracking State
            if tracking_update:
                asyncio.create_task(self.broadcast({"type": "TRACKING", "faces": tracking_update}))

            # Pruning
            now = time.time()
            for tid in list(self.face_states.keys()):
                if tid not in active_ids:
                    if now - self.face_states[tid].last_seen > 1.0: del self.face_states[tid]

            # Draw & Display
            # Draw & Display
            self.draw_ui(frame)
            self.latest_frame = frame
            
            cv2.namedWindow("IOCL Face Attendance Kiosk", cv2.WINDOW_NORMAL)
            cv2.setWindowProperty("IOCL Face Attendance Kiosk", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            cv2.imshow("IOCL Face Attendance Kiosk", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'): self.running = False
            
            await asyncio.sleep(0.001)

        self.cap.release()
        cv2.destroyAllWindows()
        await site.stop()

if __name__ == "__main__":
    kiosk = AttendanceKiosk()
    try: asyncio.run(kiosk.run())
    except KeyboardInterrupt: pass
