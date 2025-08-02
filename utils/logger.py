import logging
import csv
import os
import json
from datetime import datetime, date, timedelta
from typing import Dict, Any
import threading

class DetectionLogger:
    """Logger for detection events and system activities"""
    
    def __init__(self, logs_dir='logs'):
        self.logs_dir = logs_dir
        self.csv_lock = threading.Lock()
        
        # Ensure logs directory exists
        os.makedirs(logs_dir, exist_ok=True)
        
        # Setup file logging
        self._setup_file_logging()
        
        logging.info("DetectionLogger initialized")
    
    def _setup_file_logging(self):
        """Setup file-based logging configuration"""
        try:
            # Create formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            
            # System log file handler
            system_log_file = os.path.join(self.logs_dir, 'system.log')
            file_handler = logging.FileHandler(system_log_file)
            file_handler.setLevel(logging.INFO)
            file_handler.setFormatter(formatter)
            
            # Add handler to root logger
            root_logger = logging.getLogger()
            root_logger.addHandler(file_handler)
            
            logging.info(f"File logging setup complete: {system_log_file}")
            
        except Exception as e:
            logging.error(f"Error setting up file logging: {e}")
    
    def log_detection(self, detection_data: Dict[str, Any]):
        """Log detection event to CSV and database"""
        try:
            # Log to CSV file
            self._log_to_csv(detection_data)
            
            # Log to system log
            self._log_detection_event(detection_data)
            
        except Exception as e:
            logging.error(f"Error logging detection: {e}")
    
    def _log_to_csv(self, detection_data: Dict[str, Any]):
        """Log detection to daily CSV file"""
        try:
            with self.csv_lock:
                # Generate filename based on date
                today = date.today().strftime('%Y-%m-%d')
                csv_filename = f"counting_data_{today}.csv"
                csv_path = os.path.join(self.logs_dir, csv_filename)
                
                # Check if file exists to determine if we need to write headers
                file_exists = os.path.exists(csv_path)
                
                with open(csv_path, 'a', newline='', encoding='utf-8') as csvfile:
                    fieldnames = [
                        'timestamp', 'camera_id', 'detection_type', 'confidence',
                        'bbox_x', 'bbox_y', 'bbox_width', 'bbox_height',
                        'person_id', 'gender', 'age_range', 'direction',
                        'vehicle_type', 'license_plate', 'snapshot_path'
                    ]
                    
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    
                    # Write header if new file
                    if not file_exists:
                        writer.writeheader()
                    
                    # Prepare row data
                    row_data = {
                        'timestamp': detection_data.get('timestamp', datetime.utcnow()).strftime('%Y-%m-%d %H:%M:%S'),
                        'camera_id': detection_data.get('camera_id', ''),
                        'detection_type': detection_data.get('detection_type', ''),
                        'confidence': detection_data.get('confidence', 0.0),
                        'bbox_x': detection_data.get('bbox_x', 0),
                        'bbox_y': detection_data.get('bbox_y', 0),
                        'bbox_width': detection_data.get('bbox_width', 0),
                        'bbox_height': detection_data.get('bbox_height', 0),
                        'person_id': detection_data.get('person_id', ''),
                        'gender': detection_data.get('gender', ''),
                        'age_range': detection_data.get('age_range', ''),
                        'direction': detection_data.get('direction', ''),
                        'vehicle_type': detection_data.get('vehicle_type', ''),
                        'license_plate': detection_data.get('license_plate', ''),
                        'snapshot_path': detection_data.get('snapshot_path', '')
                    }
                    
                    writer.writerow(row_data)
                
                logging.debug(f"Detection logged to CSV: {csv_path}")
                
        except Exception as e:
            logging.error(f"Error logging to CSV: {e}")
    
    def _log_detection_event(self, detection_data: Dict[str, Any]):
        """Log detection event to system log"""
        try:
            detection_type = detection_data.get('detection_type', 'unknown')
            camera_id = detection_data.get('camera_id', 'unknown')
            confidence = detection_data.get('confidence', 0.0)
            
            log_message = f"Detection: {detection_type} on {camera_id} (confidence: {confidence:.2f})"
            
            # Add specific details based on detection type
            if detection_type == 'person':
                person_id = detection_data.get('person_id', 'unknown')
                gender = detection_data.get('gender', 'unknown')
                direction = detection_data.get('direction', 'unknown')
                log_message += f" - Person ID: {person_id}, Gender: {gender}, Direction: {direction}"
            
            elif detection_type in ['car', 'motorcycle']:
                vehicle_type = detection_data.get('vehicle_type', 'unknown')
                license_plate = detection_data.get('license_plate', 'none')
                log_message += f" - Vehicle: {vehicle_type}, Plate: {license_plate}"
            
            logging.info(log_message)
            
        except Exception as e:
            logging.error(f"Error logging detection event: {e}")
    
    def log_system_event(self, level: str, message: str, module: str = None):
        """Log system event"""
        try:
            # Log to system logger
            logger = logging.getLogger(module) if module else logging.getLogger()
            
            if level.upper() == 'ERROR':
                logger.error(message)
            elif level.upper() == 'WARNING':
                logger.warning(message)
            else:
                logger.info(message)
            
            # Also save to database if app context is available
            try:
                from app import app, db
                from models import SystemLog
                
                with app.app_context():
                    system_log = SystemLog(
                        level=level.upper(),
                        message=message,
                        module=module
                    )
                    db.session.add(system_log)
                    db.session.commit()
                    
            except Exception as db_error:
                logging.debug(f"Could not save system log to database: {db_error}")
                
        except Exception as e:
            print(f"Error in log_system_event: {e}")  # Use print as fallback
    
    def get_daily_csv_path(self, target_date: date = None) -> str:
        """Get path to daily CSV file"""
        if target_date is None:
            target_date = date.today()
        
        filename = f"counting_data_{target_date.strftime('%Y-%m-%d')}.csv"
        return os.path.join(self.logs_dir, filename)
    
    def read_daily_csv(self, target_date: date = None) -> list:
        """Read daily CSV file and return data"""
        try:
            csv_path = self.get_daily_csv_path(target_date)
            
            if not os.path.exists(csv_path):
                return []
            
            data = []
            with open(csv_path, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    data.append(row)
            
            return data
            
        except Exception as e:
            logging.error(f"Error reading daily CSV: {e}")
            return []
    
    def export_data_range(self, start_date: date, end_date: date, output_path: str):
        """Export data for a date range to single CSV file"""
        try:
            all_data = []
            
            # Collect data from all files in range
            current_date = start_date
            while current_date <= end_date:
                daily_data = self.read_daily_csv(current_date)
                all_data.extend(daily_data)
                current_date += timedelta(days=1)
            
            if not all_data:
                logging.warning("No data found for the specified date range")
                return False
            
            # Write consolidated data
            with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
                if all_data:
                    fieldnames = all_data[0].keys()
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(all_data)
            
            logging.info(f"Data exported to {output_path}")
            return True
            
        except Exception as e:
            logging.error(f"Error exporting data range: {e}")
            return False
    
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get logging statistics"""
        try:
            stats = {
                'total_log_files': 0,
                'total_detections_today': 0,
                'latest_log_file': None,
                'log_files': []
            }
            
            # Count log files
            if os.path.exists(self.logs_dir):
                log_files = [f for f in os.listdir(self.logs_dir) if f.startswith('counting_data_')]
                stats['total_log_files'] = len(log_files)
                stats['log_files'] = sorted(log_files)
                
                if log_files:
                    stats['latest_log_file'] = max(log_files)
            
            # Count today's detections
            today_data = self.read_daily_csv(date.today())
            stats['total_detections_today'] = len(today_data)
            
            return stats
            
        except Exception as e:
            logging.error(f"Error getting log statistics: {e}")
            return {}
    
    def cleanup_old_logs(self, days_to_keep: int = 30):
        """Clean up log files older than specified days"""
        try:
            cutoff_date = date.today() - timedelta(days=days_to_keep)
            deleted_count = 0
            
            if os.path.exists(self.logs_dir):
                for filename in os.listdir(self.logs_dir):
                    if filename.startswith('counting_data_') and filename.endswith('.csv'):
                        try:
                            # Extract date from filename
                            date_str = filename.replace('counting_data_', '').replace('.csv', '')
                            file_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                            
                            if file_date < cutoff_date:
                                file_path = os.path.join(self.logs_dir, filename)
                                os.remove(file_path)
                                deleted_count += 1
                                logging.info(f"Deleted old log file: {filename}")
                                
                        except ValueError:
                            # Skip files that don't match expected date format
                            continue
            
            logging.info(f"Cleanup completed: {deleted_count} old log files deleted")
            return deleted_count
            
        except Exception as e:
            logging.error(f"Error cleaning up old logs: {e}")
            return 0

# Global logger instance
detection_logger = DetectionLogger()
