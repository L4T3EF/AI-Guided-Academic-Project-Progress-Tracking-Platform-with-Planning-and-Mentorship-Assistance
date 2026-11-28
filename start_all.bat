@echo off
title Launch AI-Guided Academic Project Tracker
cd /d "%~dp0"
echo ========================================================
echo  AI-Guided Academic Project Progress Tracking Platform
echo ========================================================
echo Starting Flask Backend...
start "AI-Track Backend" cmd /c "%~dp0run_backend.bat"
timeout /t 3 /nobreak >nul
echo Starting Vite Frontend...
start "AI-Track Frontend" cmd /c "%~dp0run_frontend.bat"
echo Both services launched!
echo Access the web platform at: http://localhost:5173
echo ========================================================
