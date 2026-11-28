import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')

class Config:
    ENVIRONMENT = os.getenv('FLASK_ENV', 'development').lower()
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY')
    if not SECRET_KEY:
        if ENVIRONMENT == 'production':
            raise RuntimeError('FLASK_SECRET_KEY must be configured in production.')
        SECRET_KEY = secrets.token_urlsafe(32)
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY') or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES_DAYS = 7
    DEBUG = ENVIRONMENT != 'production'
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            'CORS_ORIGINS',
            'http://localhost:5173,http://127.0.0.1:5173'
        ).split(',')
        if origin.strip()
    ]
    
    # SQLite Database URI with normalized forward slashes for Windows compatibility
    INSTANCE_DIR = BASE_DIR / 'instance'
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH = INSTANCE_DIR / 'tracker.db'
    
    posix_path = DB_PATH.as_posix()
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URI') or f'sqlite:///{posix_path}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Google Gemini API
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.5-flash')
