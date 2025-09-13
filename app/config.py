import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask Settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-v3'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///grocery_app_v3.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Redis & Celery Configuration
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL

    # Email Configuration (for expiry notifications)
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')

    # API Keys
    SPOONACULAR_API_KEY = os.environ.get('SPOONACULAR_API_KEY')
    GOOGLE_CALENDAR_API_KEY = os.environ.get('GOOGLE_CALENDAR_API_KEY')

    # Application Settings
    DEBUG = True
    TESTING = False
    WTF_CSRF_ENABLED = True

    # Pagination
    ITEMS_PER_PAGE = 20

    # File Upload Settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    UPLOAD_FOLDER = 'app/static/uploads'

    # Expiry Notification Settings
    EXPIRY_WARNING_DAYS = 3
    NOTIFICATION_TIME_HOUR = 8  # 8 AM

    # Nutrition API Settings
    NUTRITION_CACHE_TIMEOUT = 3600  # 1 hour

    # Calendar Integration
    CALENDAR_SYNC_ENABLED = os.environ.get('CALENDAR_SYNC_ENABLED', 'false').lower() == 'true'
