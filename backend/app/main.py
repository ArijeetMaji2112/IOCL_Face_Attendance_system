import logging
import firebase_admin
from firebase_admin import credentials
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings


# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Firebase
if not firebase_admin._apps:
    cred_path = settings.FIREBASE_CREDENTIALS_PATH
    if not cred_path:
        raise ValueError("FIREBASE_CREDENTIALS_PATH not set")
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred, {
        "storageBucket": f"{cred.project_id}.appspot.com"
    })
    logger.info("Firebase Admin Initialized")

from app.api import auth, recognize, attendance, admin

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    debug=True
)

# Set all CORS enabled origins
# Set all CORS enabled origins
origins = []
if settings.BACKEND_CORS_ORIGINS:
    origins.extend([str(origin) for origin in settings.BACKEND_CORS_ORIGINS])

# Explicitly add frontend origins to ensure they work regardless of .env parsing quirks
origins.extend([
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:5173", 
    "http://127.0.0.1:5173"
])

# Remove duplicates
origins = list(set(origins))
logger.info(f"Active CORS Origins: {origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "Face Attendance API is running", "docs": "/docs"}

@app.get("/health")
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)

app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Auth"])
app.include_router(recognize.router, prefix=f"{settings.API_V1_STR}/recognize", tags=["Recognize"])
app.include_router(attendance.router, prefix=f"{settings.API_V1_STR}/attendance", tags=["Attendance"])
app.include_router(admin.router, prefix=f"{settings.API_V1_STR}/admin", tags=["Admin"])

from app.api import kiosk
app.include_router(kiosk.router, prefix=f"{settings.API_V1_STR}/kiosk", tags=["Kiosk"])
