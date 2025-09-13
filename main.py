import os
import cv2
import numpy as np
import base64
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, Response
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.utils import secure_filename
import json

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
# Setup a secret key, required by sessions
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or "attendance_secret_key_2024"
# Configure the database, relative to the app instance folder
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL") or "sqlite:///attendance.db"
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config['UPLOAD_FOLDER'] = 'uploads'

# Initialize the app with the extension
db.init_app(app)

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Database Models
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
    date = db.Column(db.Date, nullable=False, default=date.today)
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

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    """Main dashboard showing attendance overview"""
    today = date.today()
    total_users = User.query.filter_by(is_active=True).count()
    today_attendance = Attendance.query.filter_by(date=today).count()
    
    return render_template('dashboard.html', 
                         total_users=total_users,
                         today_attendance=today_attendance,
                         today=today)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page"""
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        employee_id = request.form['employee_id']
        department = request.form['department']
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            flash('User with this email already exists!', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(employee_id=employee_id).first():
            flash('Employee ID already exists!', 'error')
            return redirect(url_for('register'))
        
        # Handle photo upload
        if 'photo' not in request.files:
            flash('Please upload a photo!', 'error')
            return redirect(url_for('register'))
        
        file = request.files['photo']
        if file.filename == '':
            flash('Please select a photo!', 'error')
            return redirect(url_for('register'))
        
        if file:
            filename = secure_filename(f"{employee_id}_{file.filename}")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Extract and store face encoding
            face_encoding = extract_face_encoding(filepath)
            if face_encoding is None:
                flash('No face detected in the photo. Please upload a clear photo.', 'error')
                os.remove(filepath)  # Clean up uploaded file
                return redirect(url_for('register'))
            
            # Create new user
            user = User(
                name=name,
                email=email,
                employee_id=employee_id,
                department=department,
                face_encoding=face_encoding,
                photo_path=filepath
            )
            
            db.session.add(user)
            db.session.commit()
            
            flash('Registration successful!', 'success')
            return redirect(url_for('index'))
    
    return render_template('register.html')

@app.route('/attendance')
def attendance():
    """Attendance marking page"""
    return render_template('attendance.html')

@app.route('/camera_feed')
def camera_feed():
    """Video streaming route"""
    return Response(generate_camera_frames(), 
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    """Mark attendance via face recognition"""
    try:
        # Get image data from request
        image_data = request.json.get('image')
        if not image_data:
            return jsonify({'error': 'No image data provided'}), 400
        
        # Decode base64 image
        image_bytes = base64.b64decode(image_data.split(',')[1])
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Detect and recognize face
        user_id, confidence = recognize_face(frame)
        
        if user_id:
            user = User.query.get(user_id)
            today = date.today()
            
            # Check if already marked attendance today
            existing_attendance = Attendance.query.filter_by(
                user_id=user_id, 
                date=today
            ).first()
            
            if existing_attendance:
                if existing_attendance.check_out_time is None:
                    # Mark check-out
                    existing_attendance.check_out_time = datetime.utcnow()
                    db.session.commit()
                    return jsonify({
                        'success': True, 
                        'message': f'Check-out successful for {user.name}',
                        'action': 'check-out',
                        'time': existing_attendance.check_out_time.strftime('%H:%M:%S')
                    })
                else:
                    return jsonify({
                        'success': False, 
                        'message': f'{user.name} has already completed attendance for today'
                    })
            else:
                # Mark check-in
                attendance = Attendance(
                    user_id=user_id,
                    confidence_score=confidence,
                    date=today
                )
                db.session.add(attendance)
                db.session.commit()
                
                return jsonify({
                    'success': True, 
                    'message': f'Check-in successful for {user.name}',
                    'action': 'check-in',
                    'time': attendance.check_in_time.strftime('%H:%M:%S')
                })
        else:
            return jsonify({
                'success': False, 
                'message': 'Face not recognized. Please register first.'
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/reports')
def reports():
    """Attendance reports page"""
    # Get date range from query params
    start_date = request.args.get('start_date', date.today().strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', date.today().strftime('%Y-%m-%d'))
    
    # Parse dates
    start = datetime.strptime(start_date, '%Y-%m-%d').date()
    end = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Get attendance records
    attendance_records = db.session.query(Attendance, User).join(User).filter(
        Attendance.date.between(start, end)
    ).order_by(Attendance.date.desc(), Attendance.check_in_time.desc()).all()
    
    return render_template('reports.html', 
                         attendance_records=attendance_records,
                         start_date=start_date,
                         end_date=end_date)

def extract_face_encoding(image_path):
    """Extract face encoding from image using OpenCV"""
    try:
        # Read image
        img = cv2.imread(image_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        
        if len(faces) > 0:
            # Take the first detected face
            (x, y, w, h) = faces[0]
            
            # Extract face region
            face_region = gray[y:y+h, x:x+w]
            
            # Resize to standard size for comparison
            face_region = cv2.resize(face_region, (100, 100))
            
            # Convert to string for storage (simplified encoding)
            face_encoding = base64.b64encode(face_region.tobytes()).decode('utf-8')
            return face_encoding
        
        return None
    except Exception as e:
        print(f"Error extracting face encoding: {e}")
        return None

def recognize_face(frame):
    """Recognize face in the given frame"""
    try:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        
        if len(faces) > 0:
            (x, y, w, h) = faces[0]
            face_region = gray[y:y+h, x:x+w]
            face_region = cv2.resize(face_region, (100, 100))
            
            # Get all users
            users = User.query.filter_by(is_active=True).all()
            
            best_match = None
            best_score = float('inf')
            
            for user in users:
                if user.face_encoding:
                    # Decode stored face encoding
                    stored_face = base64.b64decode(user.face_encoding.encode('utf-8'))
                    stored_face = np.frombuffer(stored_face, dtype=np.uint8).reshape(100, 100)
                    
                    # Calculate similarity (simple MSE)
                    mse = np.mean((face_region - stored_face) ** 2)
                    
                    if mse < best_score:
                        best_score = mse
                        best_match = user.id
            
            # Threshold for recognition (adjust as needed)
            if best_score < 1000:  # This threshold may need adjustment
                confidence = 1 - (best_score / 1000)
                return best_match, confidence
        
        return None, 0
    except Exception as e:
        print(f"Error in face recognition: {e}")
        return None, 0

def generate_camera_frames():
    """Generate camera frames for live feed"""
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        # If no camera available, generate a placeholder frame
        placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(placeholder, 'No Camera Available', (150, 240), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        while True:
            ret, buffer = cv2.imencode('.jpg', placeholder)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
    else:
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Detect faces and draw rectangles
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                
                ret, buffer = cv2.imencode('.jpg', frame)
                frame = buffer.tobytes()
                
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        finally:
            cap.release()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
