@echo off
TITLE IOCL Face Attendance System - Production Launcher

echo ===================================================
echo   IOCL Face Attendance System - Production Mode
echo ===================================================

:: 1. Start Backend API (Port 8000)
echo [1/3] Starting Backend API (Uvicorn)...
start "Backend API Service" cmd /k "call venv\Scripts\activate & cd backend & uvicorn app.main:app --host 0.0.0.0 --port 8000 --log-level info"

:: 2. Start Frontend Web Server (Port 8080)
echo [2/3] Starting Frontend Web Server...
start "Frontend Web Service" cmd /k "call venv\Scripts\activate & cd frontend & python -m http.server 8080"

:: 3. Start Edge Pipeline (Port 5000)
echo [3/3] Starting Edge Pipeline & Camera...
echo Waiting 5 seconds for backend to initialize...
timeout /t 5 /nobreak >nul

call venv\Scripts\activate
python edge/pipeline.py

pause
