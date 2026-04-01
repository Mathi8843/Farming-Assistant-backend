@echo off
echo Stopping any existing backend processes...
taskkill /F /IM python.exe 2>nul
timeout /t 2 /nobreak >nul
echo.
echo Starting Backend Server on 0.0.0.0:8000...
echo This allows your phone to connect to the backend.
echo.
uvicorn main:app --reload --host 0.0.0.0 --port 8000
