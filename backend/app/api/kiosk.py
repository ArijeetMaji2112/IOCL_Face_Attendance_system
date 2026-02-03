from fastapi import APIRouter, WebSocket
from fastapi.responses import StreamingResponse
from app.services.kiosk import kiosk_service

router = APIRouter()

@router.on_event("startup")
async def startup_event():
    # EDGE MODE ENABLED: Disable Kiosk Camera to allow pipeline.py to use it
    # kiosk_service.initialize()
    
    # Start the async recognition worker (Internal Kiosk only, but harmless to run / safe to skip)
    # import asyncio
    # asyncio.create_task(kiosk_service.start_recognition_worker())
    pass

@router.get("/video")
def video_feed():
    return StreamingResponse(kiosk_service.generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await kiosk_service.connect_ws(websocket)
