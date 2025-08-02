from app import db
from flask_login import UserMixin
from datetime import datetime
from sqlalchemy import func

class User(UserMixin, db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    def __repr__(self):
        return f'<User {self.username}>'

class DetectionEvent(db.Model):
    """Model for storing detection events"""
    __tablename__ = 'detection_events'
    
    id = db.Column(db.Integer, primary_key=True)
    camera_id = db.Column(db.String(50), nullable=False)
    detection_type = db.Column(db.String(20), nullable=False)  # 'person', 'vehicle'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    confidence = db.Column(db.Float)
    bbox_x = db.Column(db.Integer)
    bbox_y = db.Column(db.Integer)
    bbox_width = db.Column(db.Integer)
    bbox_height = db.Column(db.Integer)
    snapshot_path = db.Column(db.String(255))
    
    # Person-specific attributes
    person_id = db.Column(db.String(50))  # Tracking ID
    gender = db.Column(db.String(10))  # 'male', 'female', 'unknown'
    age_range = db.Column(db.String(20))  # '20-30', etc.
    direction = db.Column(db.String(10))  # 'in', 'out'
    
    # Vehicle-specific attributes
    vehicle_type = db.Column(db.String(20))  # 'car', 'motorcycle'
    license_plate = db.Column(db.String(20))
    
    def __repr__(self):
        return f'<DetectionEvent {self.detection_type} at {self.timestamp}>'

class DailyReport(db.Model):
    """Model for daily summary reports"""
    __tablename__ = 'daily_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    report_date = db.Column(db.Date, unique=True, nullable=False)
    total_persons = db.Column(db.Integer, default=0)
    total_vehicles = db.Column(db.Integer, default=0)
    persons_in = db.Column(db.Integer, default=0)
    persons_out = db.Column(db.Integer, default=0)
    males = db.Column(db.Integer, default=0)
    females = db.Column(db.Integer, default=0)
    unknown_gender = db.Column(db.Integer, default=0)
    cars = db.Column(db.Integer, default=0)
    motorcycles = db.Column(db.Integer, default=0)
    unique_persons = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<DailyReport {self.report_date}>'

class SystemLog(db.Model):
    """Model for system logs"""
    __tablename__ = 'system_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    level = db.Column(db.String(10), nullable=False)  # INFO, WARNING, ERROR
    message = db.Column(db.Text, nullable=False)
    module = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<SystemLog {self.level}: {self.message[:50]}>'
