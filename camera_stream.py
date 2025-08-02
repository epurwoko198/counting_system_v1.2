import cv2
import threading
import time
import logging
from datetime import datetime
import random
import uuid

from app import app, db
from models import DetectionEvent, SystemLog
from detectors.yolo_detector import YOLODetector
from detectors.gender_age import GenderAgeDetector
from detectors.anpr import ANPRDetector
from trackers.deep_sort_tracker import DeepSortTracker
from utils.logger import DetectionLogger
from config import Config

class CameraStream:
    """Main camera stream processing class"""
    
    def __init__(self, camera_id='cam01', source=0):
        self.camera_id = camera_id
        self.source = source
        self.is_running = False
        self.frame = None
        self.detection_thread = None
        
        # Initialize detectors (mock implementations for now)
        self.yolo_detector = YOLODetector()
        self.gender_age_detector = GenderAgeDetector()
        self.anpr_detector = ANPRDetector()
        self.tracker = DeepSortTracker()
        self.logger = DetectionLogger()
        
        # Statistics
        self.detection_count = 0
        self.last_detection_time = None
        
        logging.info(f"CameraStream initialized for {camera_id}")
    
    def start_stream(self):
        """Start the camera stream and detection"""
        if self.is_running:
            return
        
        self.is_running = True
        self.detection_thread = threading.Thread(target=self._detection_loop)
        self.detection_thread.daemon = True
        self.detection_thread.start()
        
        # Start mock detection for demonstration
        self.mock_thread = threading.Thread(target=self._mock_detection_loop)
        self.mock_thread.daemon = True
        self.mock_thread.start()
        
        logging.info(f"Camera stream started for {self.camera_id}")
    
    def stop_stream(self):
        """Stop the camera stream"""
        self.is_running = False
        if self.detection_thread:
            self.detection_thread.join(timeout=1)
        
        logging.info(f"Camera stream stopped for {self.camera_id}")
    
    def _detection_loop(self):
        """Main detection processing loop"""
        cap = None
        
        try:
            # Try to initialize camera (will fail in headless environment)
            cap = cv2.VideoCapture(self.source)
            if not cap.isOpened():
                logging.warning(f"Cannot open camera {self.source}, using mock data")
                cap = None
        except Exception as e:
            logging.warning(f"Camera initialization failed: {e}, using mock data")
            cap = None
        
        while self.is_running:
            try:
                if cap and cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        self.frame = frame
                        self._process_frame(frame)
                    else:
                        logging.warning("Failed to read frame from camera")
                        time.sleep(1)
                else:
                    # Mock frame processing
                    time.sleep(0.1)  # Simulate frame rate
                
            except Exception as e:
                logging.error(f"Error in detection loop: {e}")
                time.sleep(1)
        
        if cap:
            cap.release()
    
    def _process_frame(self, frame):
        """Process a single frame for detections"""
        try:
            # YOLO detection
            detections = self.yolo_detector.detect(frame)
            
            # Update tracker
            tracked_objects = self.tracker.update(detections)
            
            # Process each tracked object
            for obj in tracked_objects:
                self._process_detection(frame, obj)
                
        except Exception as e:
            logging.error(f"Error processing frame: {e}")
    
    def _process_detection(self, frame, detection):
        """Process a single detection"""
        try:
            detection_type = detection.get('class', 'unknown')
            confidence = detection.get('confidence', 0.0)
            bbox = detection.get('bbox', [0, 0, 100, 100])
            track_id = detection.get('track_id', str(uuid.uuid4()))
            
            # Create detection event
            event_data = {
                'camera_id': self.camera_id,
                'detection_type': detection_type,
                'confidence': confidence,
                'bbox_x': int(bbox[0]),
                'bbox_y': int(bbox[1]),
                'bbox_width': int(bbox[2]),
                'bbox_height': int(bbox[3]),
                'timestamp': datetime.utcnow()
            }
            
            # Person-specific processing
            if detection_type == 'person':
                # Extract person region for gender/age detection
                person_region = self._extract_region(frame, bbox)
                
                # Gender and age detection
                gender, age = self.gender_age_detector.predict(person_region)
                direction = self._determine_direction(bbox, track_id)
                
                event_data.update({
                    'person_id': track_id,
                    'gender': gender,
                    'age_range': age,
                    'direction': direction
                })
            
            # Vehicle-specific processing
            elif detection_type in ['car', 'motorcycle']:
                event_data['vehicle_type'] = detection_type
                
                # License plate detection
                vehicle_region = self._extract_region(frame, bbox)
                license_plate = self.anpr_detector.detect_plate(vehicle_region)
                
                # ✅ UPDATED: Ganti ke deteksi plat real-time
                license_plate = self.anpr_detector.detect_plate_realtime(vehicle_region)
                
                if license_plate:
                    event_data['license_plate'] = license_plate
                    # ✅ Simpan hasil citra plat (opsional)
                    self.anpr_detector.save_plate_image(vehicle_region, self.camera_id)

            # Save to database
            self._save_detection(event_data)
            
            # Log detection
            self.logger.log_detection(event_data)
            
            self.detection_count += 1
            self.last_detection_time = datetime.utcnow()
            
        except Exception as e:
            logging.error(f"Error processing detection: {e}")
    
    def _extract_region(self, frame, bbox):
        """Extract region from frame based on bounding box"""
        try:
            x, y, w, h = bbox
            return frame[y:y+h, x:x+w]
        except:
            return frame  # Return full frame if extraction fails
    
    def _determine_direction(self, bbox, track_id):
        """Determine direction of movement (simplified)"""
        # This is a simplified implementation
        # In real implementation, you would track movement over time
        return random.choice(['in', 'out'])
    
    def _save_detection(self, event_data):
        """Save detection event to database"""
        try:
            with app.app_context():
                detection = DetectionEvent(**event_data)
                db.session.add(detection)
                db.session.commit()
                
                logging.debug(f"Detection saved: {detection.detection_type} at {detection.timestamp}")
                
        except Exception as e:
            logging.error(f"Error saving detection to database: {e}")
    
    def _mock_detection_loop(self):
        """Generate mock detections for demonstration"""
        detection_types = ['person', 'car', 'motorcycle']
        genders = ['male', 'female', 'unknown']
        directions = ['in', 'out']
        
        while self.is_running:
            try:
                # Generate random detection every 5-15 seconds
                time.sleep(random.uniform(5, 15))
                
                if not self.is_running:
                    break
                
                detection_type = random.choice(detection_types)
                
                event_data = {
                    'camera_id': self.camera_id,
                    'detection_type': detection_type,
                    'confidence': random.uniform(0.6, 0.95),
                    'bbox_x': random.randint(0, 500),
                    'bbox_y': random.randint(0, 300),
                    'bbox_width': random.randint(50, 200),
                    'bbox_height': random.randint(80, 300),
                    'timestamp': datetime.utcnow()
                }
                
                if detection_type == 'person':
                    event_data.update({
                        'person_id': f"person_{random.randint(1000, 9999)}",
                        'gender': random.choice(genders),
                        'age_range': random.choice(['20-30', '30-40', '40-50', '50+']),
                        'direction': random.choice(directions)
                    })
                elif detection_type in ['car', 'motorcycle']:
                    event_data['vehicle_type'] = detection_type
                    if random.random() > 0.7:  # 30% chance of license plate detection
                        event_data['license_plate'] = f"B{random.randint(1000, 9999)}ABC"
                
                self._save_detection(event_data)
                self.logger.log_detection(event_data)
                
                logging.info(f"Mock detection generated: {detection_type}")
                
            except Exception as e:
                logging.error(f"Error in mock detection loop: {e}")
    
    def get_stats(self):
        """Get current stream statistics"""
        return {
            'is_running': self.is_running,
            'detection_count': self.detection_count,
            'last_detection': self.last_detection_time.isoformat() if self.last_detection_time else None
        }

# Global camera stream instance
camera_stream = CameraStream()

def start_monitoring():
    """Start the monitoring system"""
    camera_stream.start_stream()
    logging.info("Monitoring system started")

def stop_monitoring():
    """Stop the monitoring system"""
    camera_stream.stop_stream()
    logging.info("Monitoring system stopped")

if __name__ == '__main__':
    # For testing
    start_monitoring()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_monitoring()
