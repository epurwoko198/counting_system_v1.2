import os
from datetime import timedelta
from dotenv import load_dotenv

# Load file .env
load_dotenv()

class Config:
    """Base configuration class""" 
    SECRET_KEY = os.environ.get('SESSION_SECRET', 'fallback-dev-key')
    DB_USER = os.environ.get('DB_USER')
    DB_PASSWORD = os.environ.get('DB_PASSWORD')
    DB_HOST = os.environ.get('DB_HOST')
    DB_PORT = os.environ.get('DB_PORT', '3306')
    DB_NAME = os.environ.get('DB_NAME')
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    #SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
    
    # Email configuration
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')
    
    # Detection configuration
    DETECTION_CONFIDENCE_THRESHOLD = 0.5
    TRACKING_MAX_AGE = 30
    TRACKING_MIN_HITS = 3
    
    # File paths
    LOGS_DIR = 'logs'
    SNAPSHOTS_DIR = 'snapshots'
    MODELS_DIR = 'models'
    
    # Camera configuration
    CAMERA_SOURCES = {
        'cam01': 0,  # Default camera or IP camera URL
    }
    
    # Report schedule
    DAILY_REPORT_TIME = '23:59:59'
    
    @staticmethod
    def init_app(app):
        """Initialize application with config"""
        # Create necessary directories
        os.makedirs(Config.LOGS_DIR, exist_ok=True)
        os.makedirs(Config.SNAPSHOTS_DIR, exist_ok=True)
        os.makedirs(f"{Config.SNAPSHOTS_DIR}/cam01", exist_ok=True)
        os.makedirs(Config.MODELS_DIR, exist_ok=True)

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
