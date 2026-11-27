import os
import sys
import logging
from datetime import timedelta
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

basedir = os.path.abspath(os.path.dirname(__file__))

# Prefer backend/.env for backend-only configuration.
# If root .env exists, load it first for shared settings, then let backend/.env override.
root_env = os.path.join(basedir, '..', '.env')
backend_env = os.path.join(basedir, '.env')

is_testing = os.environ.get('TESTING') == 'True' or 'pytest' in sys.modules

if os.path.exists(root_env):
    load_dotenv(root_env)

if os.path.exists(backend_env):
    load_dotenv(backend_env, override=not is_testing)
elif not os.path.exists(root_env):
    load_dotenv()

if is_testing:
    os.environ['MONGODB_DB_NAME'] = 'edupredict_test_db'
    os.environ['TESTING'] = 'True'

class Config:
    SECRET_KEY = (os.environ.get('SECRET_KEY') or '').strip() or 'super-secret-dev-key-change-in-prod-2026'
    JWT_SECRET_KEY = (os.environ.get('JWT_SECRET_KEY') or '').strip() or 'jwt-secret-dev-key-ai-predictor-2026'
    JWT_EXPIRATION_HOURS = int((os.environ.get('JWT_EXPIRATION_HOURS') or '24').strip() or 24)
    JWT_ACCESS_TOKEN_MINUTES = int((os.environ.get('JWT_ACCESS_TOKEN_MINUTES') or '15').strip() or 15)
    JWT_REFRESH_TOKEN_DAYS = int((os.environ.get('JWT_REFRESH_TOKEN_DAYS') or '7').strip() or 7)
    SESSION_INACTIVITY_MINUTES = int((os.environ.get('SESSION_INACTIVITY_MINUTES') or '30').strip() or 30)
    SESSION_COOKIE_SECURE = (os.environ.get('SESSION_COOKIE_SECURE') or 'false').strip().lower() == 'true'
    
    # Database Configuration: MongoDB Atlas ONLY (SQLite removed)
    DATABASE_BACKEND = 'mongodb'
    MONGODB_URI = (os.environ.get('MONGODB_URI') or '').strip() or None
    MONGODB_DB_NAME = (os.environ.get('MONGODB_DB_NAME') or 'edupredict_db').strip()
    
    # Uploads & Artifacts (Default 100 MB, configurable via UPLOAD_MAX_FILE_SIZE_MB)
    UPLOAD_MAX_FILE_SIZE_MB = int((os.environ.get('UPLOAD_MAX_FILE_SIZE_MB') or '100').strip() or 100)
    MAX_CONTENT_LENGTH = UPLOAD_MAX_FILE_SIZE_MB * 1024 * 1024
    UPLOAD_FOLDER = os.path.join(basedir, 'data', 'uploads')
    DATA_FOLDER = os.path.join(basedir, 'data')
    ARTIFACTS_FOLDER = os.path.join(basedir, 'artifacts')
    ALLOWED_EXTENSIONS = {'csv'}

    # Shadow Mode & Telemetry Feature Flags (Disabled by default)
    SHADOW_MODE_ENABLED = (os.environ.get('SHADOW_MODE_ENABLED') or 'false').strip().lower() == 'true'
    SHADOW_CANDIDATE_VERSION = (os.environ.get('SHADOW_CANDIDATE_VERSION') or 'lms_canonical_v1').strip()

    # CORS
    CORS_ORIGINS = [orig.strip() for orig in (os.environ.get('CORS_ORIGINS') or '*').split(',') if orig.strip()]

    # Google Authentication
    GOOGLE_CLIENT_ID = (os.environ.get('GOOGLE_CLIENT_ID') or '').strip() or None

    # SMTP Configuration for OTP & Alerts
    SMTP_HOST = (os.environ.get('SMTP_HOST') or '').strip() or None
    SMTP_PORT = int((os.environ.get('SMTP_PORT') or '587').strip() or 587)
    SMTP_USER = (os.environ.get('SMTP_USER') or '').strip() or None
    SMTP_PASSWORD = (os.environ.get('SMTP_PASSWORD') or '').strip() or None
    SMTP_USE_TLS = (os.environ.get('SMTP_USE_TLS') or 'true').strip().lower() in ('true', '1', 'yes')
    MAIL_DEFAULT_SENDER = (os.environ.get('MAIL_DEFAULT_SENDER') or '').strip() or 'noreply@edupredict.edu'


# Security validation: Warn if production environment is detected with insecure defaults
_flask_env = (os.environ.get('FLASK_ENV') or os.environ.get('ENVIRONMENT') or '').lower()
if _flask_env == 'production':
    if Config.SECRET_KEY == 'super-secret-dev-key-change-in-prod-2026':
        logger.warning("SECURITY WARNING: FLASK_ENV=production detected, but SECRET_KEY is using the default development fallback! Set a cryptographically random SECRET_KEY.")
    if Config.JWT_SECRET_KEY == 'jwt-secret-dev-key-ai-predictor-2026':
        logger.warning("SECURITY WARNING: FLASK_ENV=production detected, but JWT_SECRET_KEY is using the default development fallback! Set a secure JWT_SECRET_KEY.")


