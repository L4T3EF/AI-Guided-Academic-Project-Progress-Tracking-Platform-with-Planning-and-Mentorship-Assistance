@echo off
title AI-Track React Vite Frontend (Port 5173)
cd /d "%~dp0frontend"
echo Starting Vite Frontend on http://localhost:5173 ...
call npm run dev
pause
