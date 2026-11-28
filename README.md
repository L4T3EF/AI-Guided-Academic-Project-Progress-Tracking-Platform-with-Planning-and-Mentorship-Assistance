# AI Academic Project Tracker

A React and Flask application for student project planning, mentor feedback, milestone tracking, deadline notifications, progress calculations, risk alerts, and optional Gemini-powered mentoring. Project and milestone records are stored in SQLite.

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer and npm
- Google Gemini API key only for live AI features

## Install

From the repository root, create and activate a Python environment, then install backend dependencies:

```powershell
py -m venv backend\venv
.\backend\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

In a second terminal, install frontend dependencies:

```powershell
cd frontend
npm install
cd ..
```

For Command Prompt, activate the Python environment with:

```bat
backend\venv\Scripts\activate.bat
```

## Environment configuration

Copy `backend\.env.example` to `backend\.env`. The backend reads this file; do not put server secrets or Gemini credentials in frontend files or Vite environment variables.

```env
FLASK_ENV=development
FLASK_SECRET_KEY=
DATABASE_URI=
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.8-flash
```

- In development, an unset `FLASK_SECRET_KEY` is generated for the process. Tokens become invalid after restarting Flask. For a stable local secret, set a private random value (for example, generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`).
- Production requires a strong, private `FLASK_SECRET_KEY` and `FLASK_ENV=production`. Never commit `backend\.env`.
- An empty `DATABASE_URI` uses `backend\instance\tracker.db`. A custom SQLAlchemy URI can be set for another environment.
- Set `GEMINI_API_KEY` to enable live AI responses; otherwise, the AI endpoints return a clear configuration error. The key stays on the backend. The integration uses Google's current `google-genai` Python SDK.
- To enable Gemini, create a key in [Google AI Studio](https://aistudio.google.com/apikey), add it to `backend\.env` as `GEMINI_API_KEY=<your private key>`, and restart Flask. Do not put the key in frontend files or share it in chat.
- Adjust `CORS_ORIGINS` only for trusted frontend origins.

## Run locally

Start Flask from the repository root in one terminal:

```powershell
.\backend\venv\Scripts\Activate.ps1
python -m backend.app
```

Start Vite from the `frontend` directory in another terminal:

```powershell
npm run dev -- --host 127.0.0.1
```

Open <http://localhost:5173>. Flask listens on <http://127.0.0.1:5000>; Vite proxies `/api` requests to it. The API health check is <http://127.0.0.1:5000/api/health>.

The Windows launch scripts `start_all.bat`, `run_backend.bat`, and `run_frontend.bat` can also be used after installing dependencies.

## First use and data

Register a student or mentor account from the application. Students can create projects, assign a mentor, manage milestones, and scan schedules. Mentors can view projects assigned to them and provide feedback. Progress is calculated from milestone completion and weights; project risk is recalculated from project dates, progress, and overdue milestones.

The normal workflow uses data entered and saved to SQLite. The optional development-only seed script creates sample accounts and projects in an empty database:

```powershell
python -m backend.seed_data
```

It refuses to seed a non-empty database. Passing `--reset` drops all existing tables first and is destructive; use it only with a disposable development database:

```powershell
python -m backend.seed_data --reset
```

## Validate

Run backend tests from the repository root:

```powershell
.\backend\venv\Scripts\python.exe -m pytest backend\tests -v
```

The backend tests use isolated in-memory SQLite databases; they do not reset or modify `backend\instance\tracker.db`.

Build the frontend:

```powershell
cd frontend
npm run build
```

## API overview

All API routes are under `/api`. Protected routes require a JWT bearer token returned by login or registration.

- `/api/auth`: registration, login, current profile, password changes, mentor directory
- `/api/projects`: project CRUD, student/assigned-mentor visibility, dashboard statistics
- `/api/milestones`: milestone CRUD, progress updates, batch import
- `/api/mentor`: assigned students/projects, mentor assignment, feedback
- `/api/notifications`: persisted alerts, read state, schedule scan
- `/api/ai`: Gemini status, progress analysis, milestone recommendations, contextual chat, weekly report

## Project layout

```text
backend/
  app.py                 Flask app factory and API registration
  config.py              Environment and database configuration
  models.py              SQLAlchemy models and relationships
  routes/                Authentication, projects, milestones, mentor, AI, notifications
  services/              Risk calculation and Gemini integration
  tests/                 Isolated backend integration tests
  seed_data.py           Optional development-only sample data
frontend/
  src/
    components/          Shared layout and UI components
    context/             Authentication and notification state
    pages/               Student, mentor, project, and AI screens
    services/api.js      Axios client and API authentication
```
