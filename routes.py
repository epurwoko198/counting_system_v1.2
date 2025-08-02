from flask import render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime, date, timedelta
from sqlalchemy import func, and_
import csv
import io
import json

from app import app, db
from models import User, DetectionEvent, DailyReport, SystemLog

@app.route('/')
def index():
    """Home page with live monitoring"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            user.last_login = datetime.utcnow()
            db.session.commit()
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """Logout user"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    # Get today's statistics
    today = date.today()
    today_detections = DetectionEvent.query.filter(
        func.date(DetectionEvent.timestamp) == today
    ).all()
    
    # Calculate statistics
    stats = {
        'total_detections': len(today_detections),
        'persons': len([d for d in today_detections if d.detection_type == 'person']),
        'vehicles': len([d for d in today_detections if d.detection_type == 'vehicle']),
        'persons_in': len([d for d in today_detections if d.detection_type == 'person' and d.direction == 'in']),
        'persons_out': len([d for d in today_detections if d.detection_type == 'person' and d.direction == 'out']),
        'cars': len([d for d in today_detections if d.vehicle_type == 'car']),
        'motorcycles': len([d for d in today_detections if d.vehicle_type == 'motorcycle'])
    }
    
    # Recent detections
    recent_detections = DetectionEvent.query.order_by(
        DetectionEvent.timestamp.desc()
    ).limit(10).all()
    
    return render_template('dashboard.html', stats=stats, recent_detections=recent_detections)

@app.route('/reports')
@login_required
def reports():
    """Reports page"""
    # Get date range from query parameters
    start_date = request.args.get('start_date', date.today().strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', date.today().strftime('%Y-%m-%d'))
    
    # Query data for the date range
    detections = DetectionEvent.query.filter(
        and_(
            func.date(DetectionEvent.timestamp) >= start_date,
            func.date(DetectionEvent.timestamp) <= end_date
        )
    ).order_by(DetectionEvent.timestamp.desc()).all()
    
    return render_template('reports.html', detections=detections, 
                         start_date=start_date, end_date=end_date)

@app.route('/api/detection_data')
@login_required
def api_detection_data():
    """API endpoint for real-time detection data"""
    # Get recent detections for dashboard updates
    recent = DetectionEvent.query.order_by(
        DetectionEvent.timestamp.desc()
    ).limit(50).all()
    
    data = []
    for detection in recent:
        data.append({
            'id': detection.id,
            'type': detection.detection_type,
            'timestamp': detection.timestamp.isoformat(),
            'camera_id': detection.camera_id,
            'confidence': detection.confidence,
            'gender': detection.gender,
            'vehicle_type': detection.vehicle_type,
            'license_plate': detection.license_plate,
            'direction': detection.direction
        })
    
    return jsonify(data)

@app.route('/api/daily_stats')
@login_required
def api_daily_stats():
    """API endpoint for daily statistics"""
    # Get last 7 days of data
    days_data = []
    for i in range(7):
        target_date = date.today() - timedelta(days=i)
        day_detections = DetectionEvent.query.filter(
            func.date(DetectionEvent.timestamp) == target_date
        ).all()
        
        days_data.append({
            'date': target_date.strftime('%Y-%m-%d'),
            'persons': len([d for d in day_detections if d.detection_type == 'person']),
            'vehicles': len([d for d in day_detections if d.detection_type == 'vehicle'])
        })
    
    return jsonify(days_data)

@app.route('/export/csv')
@login_required
def export_csv():
    """Export detection data as CSV"""
    start_date = request.args.get('start_date', date.today().strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', date.today().strftime('%Y-%m-%d'))
    
    detections = DetectionEvent.query.filter(
        and_(
            func.date(DetectionEvent.timestamp) >= start_date,
            func.date(DetectionEvent.timestamp) <= end_date
        )
    ).order_by(DetectionEvent.timestamp.asc()).all()
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Timestamp', 'Camera ID', 'Detection Type', 'Confidence',
        'Gender', 'Direction', 'Vehicle Type', 'License Plate'
    ])
    
    # Data rows
    for detection in detections:
        writer.writerow([
            detection.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            detection.camera_id,
            detection.detection_type,
            detection.confidence,
            detection.gender or '',
            detection.direction or '',
            detection.vehicle_type or '',
            detection.license_plate or ''
        ])
    
    # Create file-like object
    output.seek(0)
    file_data = io.BytesIO()
    file_data.write(output.getvalue().encode('utf-8'))
    file_data.seek(0)
    
    filename = f"detection_report_{start_date}_to_{end_date}.csv"
    
    return send_file(
        file_data,
        mimetype='text/csv',
        as_attachment=True,
        download_name=filename
    )

@app.route('/users')
@login_required
def users():
    """User management page (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    users = User.query.all()
    return render_template('users.html', users=users)

@app.route('/users/create', methods=['POST'])
@login_required
def create_user():
    """Create new user (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    username = request.form['username']
    email = request.form['email']
    password = request.form['password']
    is_admin = 'is_admin' in request.form
    
    # Check if user already exists
    if User.query.filter_by(username=username).first():
        flash('Username already exists!', 'error')
        return redirect(url_for('users'))
    
    if User.query.filter_by(email=email).first():
        flash('Email already exists!', 'error')
        return redirect(url_for('users'))
    
    # Create new user
    new_user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        is_admin=is_admin
    )
    
    db.session.add(new_user)
    db.session.commit()
    
    flash(f'User {username} created successfully!', 'success')
    return redirect(url_for('users'))

@app.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    """Delete user (admin only)"""
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Cannot delete your own account!', 'error')
        return redirect(url_for('users'))
    
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User {user.username} deleted successfully!', 'success')
    return redirect(url_for('users'))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
