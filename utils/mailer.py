import smtplib
import logging
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, date, timedelta
from typing import List, Optional
import csv
import io

from config import Config

class EmailReporter:
    """Email reporting system for daily detection reports"""
    
    def __init__(self):
        self.smtp_server = os.getenv('MAIL_SERVER', Config.MAIL_SERVER)
        self.smtp_port = int(os.getenv('MAIL_PORT', Config.MAIL_PORT))
        self.use_tls = os.getenv('MAIL_USE_TLS', 'true').lower() in ['true', '1', 'yes']
        self.username = os.getenv('MAIL_USERNAME', Config.MAIL_USERNAME)
        self.password = os.getenv('MAIL_PASSWORD', Config.MAIL_PASSWORD)
        self.default_sender = os.getenv('MAIL_DEFAULT_SENDER', Config.MAIL_DEFAULT_SENDER)
        
        # Email configuration
        self.recipients = self._load_recipients()
        
        logging.info("EmailReporter initialized")
    
    def _load_recipients(self) -> List[str]:
        """Load email recipients from environment or config"""
        try:
            # Try to get recipients from environment variable
            recipients_env = os.getenv('MAIL_RECIPIENTS', '')
            if recipients_env:
                return [email.strip() for email in recipients_env.split(',')]
            
            # Default recipients
            return ['admin@velodrome.com']
            
        except Exception as e:
            logging.error(f"Error loading email recipients: {e}")
            return []
    
    def send_daily_report(self, report_date: date = None) -> bool:
        """Send daily detection report via email"""
        try:
            if report_date is None:
                report_date = date.today() - timedelta(days=1)  # Previous day
            
            # Generate report data
            report_data = self._generate_daily_report_data(report_date)
            
            if not report_data:
                logging.warning(f"No data available for daily report: {report_date}")
                return False
            
            # Create email content
            subject = f"Velodrome Daily Detection Report - {report_date.strftime('%Y-%m-%d')}"
            html_body = self._create_html_report(report_data, report_date)
            text_body = self._create_text_report(report_data, report_date)
            
            # Create CSV attachment
            csv_attachment = self._create_csv_attachment(report_data, report_date)
            
            # Send email
            success = self._send_email(
                subject=subject,
                html_body=html_body,
                text_body=text_body,
                attachments=[csv_attachment] if csv_attachment else []
            )
            
            if success:
                logging.info(f"Daily report sent successfully for {report_date}")
            else:
                logging.error(f"Failed to send daily report for {report_date}")
            
            return success
            
        except Exception as e:
            logging.error(f"Error sending daily report: {e}")
            return False
    
    def _generate_daily_report_data(self, report_date: date) -> dict:
        """Generate daily report data from database"""
        try:
            from app import app, db
            from models import DetectionEvent
            from sqlalchemy import func, and_
            
            with app.app_context():
                # Query detections for the specified date
                detections = DetectionEvent.query.filter(
                    func.date(DetectionEvent.timestamp) == report_date
                ).all()
                
                if not detections:
                    return None
                
                # Calculate statistics
                stats = {
                    'total_detections': len(detections),
                    'persons': len([d for d in detections if d.detection_type == 'person']),
                    'vehicles': len([d for d in detections if d.detection_type in ['car', 'motorcycle']]),
                    'persons_in': len([d for d in detections if d.detection_type == 'person' and d.direction == 'in']),
                    'persons_out': len([d for d in detections if d.detection_type == 'person' and d.direction == 'out']),
                    'males': len([d for d in detections if d.gender == 'male']),
                    'females': len([d for d in detections if d.gender == 'female']),
                    'unknown_gender': len([d for d in detections if d.gender == 'unknown']),
                    'cars': len([d for d in detections if d.vehicle_type == 'car']),
                    'motorcycles': len([d for d in detections if d.vehicle_type == 'motorcycle']),
                    'unique_persons': len(set([d.person_id for d in detections if d.person_id])),
                    'license_plates_detected': len([d for d in detections if d.license_plate])
                }
                
                # Get hourly breakdown
                hourly_data = {}
                for detection in detections:
                    hour = detection.timestamp.hour
                    if hour not in hourly_data:
                        hourly_data[hour] = {'persons': 0, 'vehicles': 0}
                    
                    if detection.detection_type == 'person':
                        hourly_data[hour]['persons'] += 1
                    elif detection.detection_type in ['car', 'motorcycle']:
                        hourly_data[hour]['vehicles'] += 1
                
                return {
                    'stats': stats,
                    'hourly_data': hourly_data,
                    'detections': detections,
                    'date': report_date
                }
                
        except Exception as e:
            logging.error(f"Error generating daily report data: {e}")
            return None
    
    def _create_html_report(self, report_data: dict, report_date: date) -> str:
        """Create HTML email body for daily report"""
        try:
            stats = report_data['stats']
            hourly_data = report_data['hourly_data']
            
            html = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #333; }}
                    h2 {{ color: #666; }}
                    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                    th {{ background-color: #f2f2f2; }}
                    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }}
                    .stat-card {{ background: #f9f9f9; padding: 15px; border-radius: 5px; }}
                    .stat-number {{ font-size: 24px; font-weight: bold; color: #007bff; }}
                </style>
            </head>
            <body>
                <h1>Velodrome Daily Detection Report</h1>
                <h2>Date: {report_date.strftime('%B %d, %Y')}</h2>
                
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-number">{stats['total_detections']}</div>
                        <div>Total Detections</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">{stats['persons']}</div>
                        <div>Persons Detected</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">{stats['vehicles']}</div>
                        <div>Vehicles Detected</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number">{stats['unique_persons']}</div>
                        <div>Unique Persons</div>
                    </div>
                </div>
                
                <h2>Person Analytics</h2>
                <table>
                    <tr><th>Metric</th><th>Count</th></tr>
                    <tr><td>Persons In</td><td>{stats['persons_in']}</td></tr>
                    <tr><td>Persons Out</td><td>{stats['persons_out']}</td></tr>
                    <tr><td>Males</td><td>{stats['males']}</td></tr>
                    <tr><td>Females</td><td>{stats['females']}</td></tr>
                    <tr><td>Unknown Gender</td><td>{stats['unknown_gender']}</td></tr>
                </table>
                
                <h2>Vehicle Analytics</h2>
                <table>
                    <tr><th>Metric</th><th>Count</th></tr>
                    <tr><td>Cars</td><td>{stats['cars']}</td></tr>
                    <tr><td>Motorcycles</td><td>{stats['motorcycles']}</td></tr>
                    <tr><td>License Plates Detected</td><td>{stats['license_plates_detected']}</td></tr>
                </table>
                
                <h2>Hourly Breakdown</h2>
                <table>
                    <tr><th>Hour</th><th>Persons</th><th>Vehicles</th></tr>
            """
            
            for hour in range(24):
                data = hourly_data.get(hour, {'persons': 0, 'vehicles': 0})
                html += f"<tr><td>{hour:02d}:00</td><td>{data['persons']}</td><td>{data['vehicles']}</td></tr>"
            
            html += """
                </table>
                
                <p><em>This is an automated report generated by the Velodrome Monitoring System.</em></p>
            </body>
            </html>
            """
            
            return html
            
        except Exception as e:
            logging.error(f"Error creating HTML report: {e}")
            return f"<html><body><h1>Error generating report</h1><p>{str(e)}</p></body></html>"
    
    def _create_text_report(self, report_data: dict, report_date: date) -> str:
        """Create plain text email body for daily report"""
        try:
            stats = report_data['stats']
            
            text = f"""
VELODROME DAILY DETECTION REPORT
Date: {report_date.strftime('%B %d, %Y')}

SUMMARY
=======
Total Detections: {stats['total_detections']}
Persons Detected: {stats['persons']}
Vehicles Detected: {stats['vehicles']}
Unique Persons: {stats['unique_persons']}

PERSON ANALYTICS
================
Persons In: {stats['persons_in']}
Persons Out: {stats['persons_out']}
Males: {stats['males']}
Females: {stats['females']}
Unknown Gender: {stats['unknown_gender']}

VEHICLE ANALYTICS
=================
Cars: {stats['cars']}
Motorcycles: {stats['motorcycles']}
License Plates Detected: {stats['license_plates_detected']}

This is an automated report generated by the Velodrome Monitoring System.
            """
            
            return text.strip()
            
        except Exception as e:
            logging.error(f"Error creating text report: {e}")
            return f"Error generating report: {str(e)}"
    
    def _create_csv_attachment(self, report_data: dict, report_date: date) -> dict:
        """Create CSV attachment with detailed detection data"""
        try:
            detections = report_data['detections']
            
            # Create CSV content in memory
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Header
            writer.writerow([
                'Timestamp', 'Camera ID', 'Detection Type', 'Confidence',
                'Person ID', 'Gender', 'Age Range', 'Direction',
                'Vehicle Type', 'License Plate'
            ])
            
            # Data rows
            for detection in detections:
                writer.writerow([
                    detection.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    detection.camera_id,
                    detection.detection_type,
                    detection.confidence,
                    detection.person_id or '',
                    detection.gender or '',
                    detection.age_range or '',
                    detection.direction or '',
                    detection.vehicle_type or '',
                    detection.license_plate or ''
                ])
            
            csv_content = output.getvalue()
            output.close()
            
            return {
                'filename': f"velodrome_detections_{report_date.strftime('%Y%m%d')}.csv",
                'content': csv_content.encode('utf-8'),
                'mimetype': 'text/csv'
            }
            
        except Exception as e:
            logging.error(f"Error creating CSV attachment: {e}")
            return None
    
    def _send_email(self, subject: str, html_body: str, text_body: str, attachments: List[dict] = None) -> bool:
        """Send email with optional attachments"""
        try:
            if not self.recipients:
                logging.warning("No email recipients configured")
                return False
            
            if not all([self.smtp_server, self.username, self.password]):
                logging.warning("Email configuration incomplete")
                return False
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.default_sender or self.username
            msg['To'] = ', '.join(self.recipients)
            
            # Add text and HTML parts
            text_part = MIMEText(text_body, 'plain')
            html_part = MIMEText(html_body, 'html')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Add attachments
            if attachments:
                for attachment in attachments:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment['content'])
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {attachment["filename"]}'
                    )
                    msg.attach(part)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                
                server.login(self.username, self.password)
                server.send_message(msg)
            
            logging.info(f"Email sent successfully to {len(self.recipients)} recipients")
            return True
            
        except Exception as e:
            logging.error(f"Error sending email: {e}")
            return False
    
    def send_alert_email(self, alert_type: str, message: str) -> bool:
        """Send alert email for system events"""
        try:
            subject = f"Velodrome System Alert - {alert_type}"
            
            html_body = f"""
            <html>
            <body>
                <h2>System Alert</h2>
                <p><strong>Alert Type:</strong> {alert_type}</p>
                <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p><strong>Message:</strong></p>
                <p>{message}</p>
                <hr>
                <p><em>This is an automated alert from the Velodrome Monitoring System.</em></p>
            </body>
            </html>
            """
            
            text_body = f"""
VELODROME SYSTEM ALERT

Alert Type: {alert_type}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Message: {message}

This is an automated alert from the Velodrome Monitoring System.
            """
            
            return self._send_email(subject, html_body, text_body)
            
        except Exception as e:
            logging.error(f"Error sending alert email: {e}")
            return False
    
    def test_email_configuration(self) -> bool:
        """Test email configuration by sending a test email"""
        try:
            subject = "Velodrome Email Test"
            html_body = "<html><body><h2>Email Test</h2><p>Email configuration is working correctly!</p></body></html>"
            text_body = "Email Test\n\nEmail configuration is working correctly!"
            
            return self._send_email(subject, html_body, text_body)
            
        except Exception as e:
            logging.error(f"Email test failed: {e}")
            return False

# Global email reporter instance
email_reporter = EmailReporter()
