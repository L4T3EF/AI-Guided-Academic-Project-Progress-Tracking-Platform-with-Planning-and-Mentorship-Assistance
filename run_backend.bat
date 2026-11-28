@echo off
title AI-Track Flask Backend (Port 5000)
cd /d "%~dp0"
echo Starting Flask Backend on http://127.0.0.1:5000 ...
set PYTHONPATH=%~dp0
call .\backend\venv\Scripts\activate.bat
python -m backend.app
pause
