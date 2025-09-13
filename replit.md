# Overview

This is a face recognition attendance system built with Flask that allows users to register with their photos and mark attendance through real-time face detection. The system stores user information in a database and provides dashboard functionality to view attendance records and generate reports.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Template Engine**: Uses Jinja2 templates with a base template system for consistent UI
- **CSS Framework**: Bootstrap 5.1.3 for responsive design with custom styling
- **JavaScript**: Vanilla JavaScript for camera interaction and attendance marking
- **UI Components**: Card-based layout with Bootstrap icons for visual consistency

## Backend Architecture
- **Web Framework**: Flask as the main web application framework
- **Database ORM**: SQLAlchemy with DeclarativeBase for database operations
- **Database Models**: Single User model storing employee/student information with face encoding
- **Route Structure**: RESTful routes for registration, attendance, dashboard, and reports
- **File Handling**: Werkzeug secure filename handling for photo uploads

## Computer Vision Integration
- **Face Detection**: OpenCV's Haar Cascade classifiers for face detection
- **Camera Feed**: Real-time video streaming through Flask routes
- **Face Recognition**: Face encoding storage and comparison (framework set up but encoding logic not fully implemented)
- **Image Processing**: Base64 encoding for image data transmission

## Data Storage Solutions
- **Primary Database**: SQLite as default with PostgreSQL support via DATABASE_URL environment variable
- **Connection Pooling**: SQLAlchemy engine options with pool recycling and pre-ping
- **File Storage**: Local filesystem storage for uploaded photos in 'uploads' directory
- **Face Data**: Text field storage for face encodings in the database

## Security and Configuration
- **Secret Key Management**: Environment variable-based secret key with fallback
- **File Upload Security**: Secure filename handling and upload folder management
- **Database Security**: SQLAlchemy ORM protection against SQL injection
- **Session Management**: Flask sessions for user state management

# External Dependencies

## Core Web Framework
- **Flask**: Main web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **Werkzeug**: WSGI utilities and secure file handling

## Computer Vision Libraries
- **OpenCV (cv2)**: Face detection and image processing
- **NumPy**: Array operations for image data
- **Base64**: Image encoding for web transmission

## Frontend Libraries
- **Bootstrap 5.1.3**: CSS framework (CDN)
- **Bootstrap Icons 1.7.2**: Icon library (CDN)
- **HTML5**: Template structure with Jinja2

## Development Environment
- **Python Virtual Environment**: Legacy venv migrated to new infrastructure
- **Environment Variables**: DATABASE_URL, FLASK_SECRET_KEY configuration
- **File System**: Local uploads directory for photo storage

## Database Support
- **SQLite**: Default database for development
- **PostgreSQL**: Production database support via connection string
- **Connection Management**: Pool recycling and health checks configured