from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

# Import the db instance from main.py - this will be set up there
from main import db

class User(db.Model):
    """User model for storing employee/student information"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    employee_id = db.Column(db.String(50), unique=True, nullable=False)
    department = db.Column(db.String(100))
    face_encoding = db.Column(db.Text)  # Store face encoding as text
    photo_path = db.Column(db.String(200))  # Store path to user's photo
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to attendance records
    attendances = db.relationship('Attendance', backref='user', lazy=True)
    
    def __repr__(self):
        return f'<User {self.name}>'

class Attendance(db.Model):
    """Attendance model for storing check-in/check-out records"""
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    check_in_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    check_out_time = db.Column(db.DateTime)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date())
    status = db.Column(db.String(20), default='present')  # present, late, absent
    confidence_score = db.Column(db.Float)  # Face recognition confidence
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Attendance {self.user.name} - {self.date}>'
    
    @property
    def duration(self):
        """Calculate work duration if both check-in and check-out are recorded"""
        if self.check_out_time:
            return self.check_out_time - self.check_in_time
        return None