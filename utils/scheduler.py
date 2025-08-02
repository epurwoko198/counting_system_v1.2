import schedule
import time
import threading
import logging
from datetime import datetime, date, timedelta
from typing import Callable, Dict, Any

from utils.mailer import email_reporter
from utils.logger import detection_logger

class ReportScheduler:
    """Scheduler for automated reports and maintenance tasks"""
    
    def __init__(self):
        self.is_running = False
        self.scheduler_thread = None
        self.jobs = {}
        
        # Setup default schedules
        self._setup_default_schedules()
        
        logging.info("ReportScheduler initialized")
    
    def _setup_default_schedules(self):
        """Setup default scheduled tasks"""
        try:
            # Daily report at 23:59:59
            schedule.every().day.at("23:59:59").do(self._send_daily_report)
            self.jobs['daily_report'] = "23:59:59"
            
            # Weekly cleanup on Sunday at 02:00
            schedule.every().sunday.at("02:00").do(self._weekly_cleanup)
            self.jobs['weekly_cleanup'] = "Sunday 02:00"
            
            # Hourly system health check
            schedule.every().hour.at(":00").do(self._system_health_check)
            self.jobs['health_check'] = "Every hour"
            
            logging.info("Default schedules configured")
            
        except Exception as e:
            logging.error(f"Error setting up default schedules: {e}")
    
    def start_scheduler(self):
        """Start the scheduler in a separate thread"""
        if self.is_running:
            logging.warning("Scheduler is already running")
            return
        
        self.is_running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler)
        self.scheduler_thread.daemon = True
        self.scheduler_thread.start()
        
        logging.info("ReportScheduler started")
    
    def stop_scheduler(self):
        """Stop the scheduler"""
        self.is_running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        
        logging.info("ReportScheduler stopped")
    
    def _run_scheduler(self):
        """Main scheduler loop"""
        while self.is_running:
            try:
                schedule.run_pending()
                time.sleep(1)  # Check every second
                
            except Exception as e:
                logging.error(f"Error in scheduler loop: {e}")
                time.sleep(10)  # Wait before retrying
    
    def _send_daily_report(self):
        """Send daily detection report"""
        try:
            logging.info("Starting daily report generation...")
            
            # Generate report for yesterday
            report_date = date.today() - timedelta(days=1)
            
            # Send email report
            success = email_reporter.send_daily_report(report_date)
            
            if success:
                logging.info(f"Daily report sent successfully for {report_date}")
                detection_logger.log_system_event(
                    'INFO', 
                    f'Daily report sent successfully for {report_date}',
                    'scheduler'
                )
            else:
                logging.error(f"Failed to send daily report for {report_date}")
                detection_logger.log_system_event(
                    'ERROR', 
                    f'Failed to send daily report for {report_date}',
                    'scheduler'
                )
            
            # Generate and save daily summary to database
            self._generate_daily_summary(report_date)
            
        except Exception as e:
            logging.error(f"Error in daily report task: {e}")
            detection_logger.log_system_event(
                'ERROR', 
                f'Error in daily report task: {str(e)}',
                'scheduler'
            )
    
    def _generate_daily_summary(self, target_date: date):
        """Generate and save daily summary to database"""
        try:
            from app import app, db
            from models import DetectionEvent, DailyReport
            from sqlalchemy import func
            
            with app.app_context():
                # Check if summary already exists
                existing_summary = DailyReport.query.filter_by(report_date=target_date).first()
                if existing_summary:
                    logging.info(f"Daily summary already exists for {target_date}")
                    return
                
                # Query detections for the date
                detections = DetectionEvent.query.filter(
                    func.date(DetectionEvent.timestamp) == target_date
                ).all()
                
                # Calculate statistics
                stats = {
                    'total_persons': len([d for d in detections if d.detection_type == 'person']),
                    'total_vehicles': len([d for d in detections if d.detection_type in ['car', 'motorcycle']]),
                    'persons_in': len([d for d in detections if d.detection_type == 'person' and d.direction == 'in']),
                    'persons_out': len([d for d in detections if d.detection_type == 'person' and d.direction == 'out']),
                    'males': len([d for d in detections if d.gender == 'male']),
                    'females': len([d for d in detections if d.gender == 'female']),
                    'unknown_gender': len([d for d in detections if d.gender == 'unknown']),
                    'cars': len([d for d in detections if d.vehicle_type == 'car']),
                    'motorcycles': len([d for d in detections if d.vehicle_type == 'motorcycle']),
                    'unique_persons': len(set([d.person_id for d in detections if d.person_id]))
                }
                
                # Create daily report record
                daily_report = DailyReport(
                    report_date=target_date,
                    **stats
                )
                
                db.session.add(daily_report)
                db.session.commit()
                
                logging.info(f"Daily summary saved for {target_date}")
                
        except Exception as e:
            logging.error(f"Error generating daily summary: {e}")
    
    def _weekly_cleanup(self):
        """Perform weekly maintenance tasks"""
        try:
            logging.info("Starting weekly cleanup...")
            
            # Clean up old log files (keep 30 days)
            deleted_count = detection_logger.cleanup_old_logs(days_to_keep=30)
            
            # Clean up old detection events (keep 90 days)
            self._cleanup_old_detections(days_to_keep=90)
            
            # Clean up old system logs (keep 60 days)
            self._cleanup_old_system_logs(days_to_keep=60)
            
            logging.info(f"Weekly cleanup completed: {deleted_count} log files deleted")
            
            detection_logger.log_system_event(
                'INFO', 
                f'Weekly cleanup completed: {deleted_count} log files deleted',
                'scheduler'
            )
            
        except Exception as e:
            logging.error(f"Error in weekly cleanup: {e}")
            detection_logger.log_system_event(
                'ERROR', 
                f'Error in weekly cleanup: {str(e)}',
                'scheduler'
            )
    
    def _cleanup_old_detections(self, days_to_keep: int = 90):
        """Clean up old detection events from database"""
        try:
            from app import app, db
            from models import DetectionEvent
            
            with app.app_context():
                cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
                
                # Delete old detection events
                deleted_count = DetectionEvent.query.filter(
                    DetectionEvent.timestamp < cutoff_date
                ).delete()
                
                db.session.commit()
                
                logging.info(f"Deleted {deleted_count} old detection events")
                
        except Exception as e:
            logging.error(f"Error cleaning up old detections: {e}")
    
    def _cleanup_old_system_logs(self, days_to_keep: int = 60):
        """Clean up old system logs from database"""
        try:
            from app import app, db
            from models import SystemLog
            
            with app.app_context():
                cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
                
                # Delete old system logs
                deleted_count = SystemLog.query.filter(
                    SystemLog.timestamp < cutoff_date
                ).delete()
                
                db.session.commit()
                
                logging.info(f"Deleted {deleted_count} old system logs")
                
        except Exception as e:
            logging.error(f"Error cleaning up old system logs: {e}")
    
    def _system_health_check(self):
        """Perform hourly system health check"""
        try:
            from app import app, db
            from models import DetectionEvent
            from camera_stream import camera_stream
            
            # Check database connection
            db_healthy = self._check_database_health()
            
            # Check camera stream status
            stream_stats = camera_stream.get_stats()
            stream_healthy = stream_stats.get('is_running', False)
            
            # Check recent detections (last hour)
            with app.app_context():
                one_hour_ago = datetime.utcnow() - timedelta(hours=1)
                recent_detections = DetectionEvent.query.filter(
                    DetectionEvent.timestamp >= one_hour_ago
                ).count()
            
            # Log health status
            health_status = {
                'database': 'OK' if db_healthy else 'ERROR',
                'camera_stream': 'OK' if stream_healthy else 'ERROR',
                'recent_detections': recent_detections,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            if db_healthy and stream_healthy:
                logging.debug(f"System health check: All systems OK, {recent_detections} detections in last hour")
            else:
                logging.warning(f"System health check: Issues detected - {health_status}")
                
                # Send alert email for critical issues
                if not db_healthy or not stream_healthy:
                    alert_message = f"System health issues detected:\n"
                    if not db_healthy:
                        alert_message += "- Database connection failed\n"
                    if not stream_healthy:
                        alert_message += "- Camera stream not running\n"
                    
                    email_reporter.send_alert_email("System Health Alert", alert_message)
            
        except Exception as e:
            logging.error(f"Error in system health check: {e}")
    
    def _check_database_health(self) -> bool:
        """Check if database connection is healthy"""
        try:
            from app import app, db
            
            with app.app_context():
                # Simple query to test connection
                db.session.execute('SELECT 1')
                return True
                
        except Exception as e:
            logging.error(f"Database health check failed: {e}")
            return False
    
    def add_custom_job(self, job_name: str, schedule_time: str, job_function: Callable):
        """Add a custom scheduled job"""
        try:
            # Parse schedule and add job
            # This is a simplified implementation - could be extended for more complex schedules
            if schedule_time.endswith(':00'):  # Daily time format
                schedule.every().day.at(schedule_time).do(job_function)
            else:
                logging.warning(f"Unsupported schedule format: {schedule_time}")
                return False
            
            self.jobs[job_name] = schedule_time
            logging.info(f"Custom job added: {job_name} at {schedule_time}")
            return True
            
        except Exception as e:
            logging.error(f"Error adding custom job: {e}")
            return False
    
    def remove_job(self, job_name: str):
        """Remove a scheduled job"""
        try:
            if job_name in self.jobs:
                # Note: This is simplified - would need to track job objects for proper removal
                del self.jobs[job_name]
                logging.info(f"Job removed: {job_name}")
                return True
            else:
                logging.warning(f"Job not found: {job_name}")
                return False
                
        except Exception as e:
            logging.error(f"Error removing job: {e}")
            return False
    
    def get_job_status(self) -> Dict[str, Any]:
        """Get status of all scheduled jobs"""
        return {
            'is_running': self.is_running,
            'active_jobs': self.jobs.copy(),
            'next_run': str(schedule.next_run()) if schedule.jobs else None,
            'total_jobs': len(schedule.jobs)
        }
    
    def force_daily_report(self, target_date: date = None):
        """Manually trigger daily report generation"""
        try:
            if target_date is None:
                target_date = date.today() - timedelta(days=1)
            
            logging.info(f"Manually triggering daily report for {target_date}")
            
            success = email_reporter.send_daily_report(target_date)
            self._generate_daily_summary(target_date)
            
            return success
            
        except Exception as e:
            logging.error(f"Error in manual daily report: {e}")
            return False

# Global scheduler instance
report_scheduler = ReportScheduler()

def start_scheduling():
    """Start the report scheduler"""
    report_scheduler.start_scheduler()

def stop_scheduling():
    """Stop the report scheduler"""
    report_scheduler.stop_scheduler()
