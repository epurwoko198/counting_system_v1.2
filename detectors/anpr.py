import logging
import random
import string
import cv2
import numpy as np
from typing import Optional, List, Dict

class ANPRDetector:
    """Automatic Number Plate Recognition using EasyOCR (mock implementation)"""
    
    def __init__(self, languages=['en'], gpu=False):
        self.languages = languages
        self.gpu = gpu
        self.reader = None
        
        # Indonesian license plate patterns
        self.plate_patterns = [
            r'^[A-Z]{1,2}\s?\d{1,4}\s?[A-Z]{1,3}$',  # Standard format: B 1234 ABC
            r'^[A-Z]{1}\s?\d{1,4}\s?[A-Z]{2,3}$',     # Single letter: B 1234 AB
        ]
        
        logging.info("ANPRDetector initialized (mock implementation)")
    
    def load_model(self):
        """Load EasyOCR model"""
        try:
            # In real implementation:
            # import easyocr
            # self.reader = easyocr.Reader(self.languages, gpu=self.gpu)
            
            logging.info("EasyOCR model loaded successfully (mock)")
            return True
            
        except Exception as e:
            logging.error(f"Error loading EasyOCR model: {e}")
            return False
    
    def detect_plate(self, vehicle_region) -> Optional[str]:
        """
        Detect license plate from vehicle region
        
        Args:
            vehicle_region: Cropped vehicle image
            
        Returns:
            License plate text or None if not detected
        """
        try:
            if vehicle_region is None or vehicle_region.size == 0:
                return None
            
            # Mock license plate detection
            if random.random() < 0.3:  # 30% chance of successful detection
                plate_text = self._generate_mock_plate()
                logging.debug(f"License plate detected: {plate_text}")
                return plate_text
            
            return None
            
        except Exception as e:
            logging.error(f"Error detecting license plate: {e}")
            return None
    
    def detect_plate_realtime(self, vehicle_region) -> Optional[str]:
        """
        Real-time license plate detection using EasyOCR
        This method would be used when integrating actual EasyOCR
        """
        try:
            if self.reader is None:
                if not self.load_model():
                    return self.detect_plate(vehicle_region)  # Fallback to mock
            
            # Preprocess image for better OCR results
            processed_image = self._preprocess_for_ocr(vehicle_region)
            
            # Perform OCR
            results = self.reader.readtext(processed_image)
            
            # Extract and validate license plate
            plate_text = self._extract_plate_from_results(results)
            
            return plate_text
            
        except Exception as e:
            logging.error(f"Error in real-time plate detection: {e}")
            return None
    
    def _generate_mock_plate(self) -> str:
        """Generate mock Indonesian license plate"""
        # Indonesian license plate format: [Area][Number][Suffix]
        # Example: B 1234 ABC, D 5678 EF
        
        areas = ['B', 'D', 'F', 'A', 'E', 'H', 'L', 'N', 'R', 'T']  # Jakarta, Bandung, etc.
        area = random.choice(areas)
        
        number = random.randint(1, 9999)
        
        # Generate suffix (1-3 letters)
        suffix_length = random.choice([2, 3])
        suffix = ''.join(random.choices(string.ascii_uppercase, k=suffix_length))
        
        return f"{area} {number} {suffix}"
    
    def _preprocess_for_ocr(self, image):
        """Preprocess image for better OCR results"""
        try:
            if image is None or image.size == 0:
                return None
            
            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply threshold to get binary image
            _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Morphological operations to clean up
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            return cleaned
            
        except Exception as e:
            logging.error(f"Error preprocessing image for OCR: {e}")
            return image
    
    def _extract_plate_from_results(self, ocr_results) -> Optional[str]:
        """Extract license plate text from OCR results"""
        try:
            if not ocr_results:
                return None
            
            # Sort results by confidence
            sorted_results = sorted(ocr_results, key=lambda x: x[2], reverse=True)
            
            for bbox, text, confidence in sorted_results:
                # Clean and validate text
                cleaned_text = self._clean_plate_text(text)
                
                if self._validate_plate_format(cleaned_text) and confidence > 0.5:
                    return cleaned_text
            
            return None
            
        except Exception as e:
            logging.error(f"Error extracting plate from OCR results: {e}")
            return None
    
    def _clean_plate_text(self, text) -> str:
        """Clean OCR text to match license plate format"""
        try:
            # Remove special characters and normalize
            cleaned = ''.join(c for c in text if c.isalnum() or c.isspace())
            cleaned = ' '.join(cleaned.split())  # Normalize whitespace
            cleaned = cleaned.upper()
            
            return cleaned
            
        except Exception as e:
            logging.error(f"Error cleaning plate text: {e}")
            return text
    
    def _validate_plate_format(self, text) -> bool:
        """Validate if text matches license plate format"""
        try:
            import re
            
            for pattern in self.plate_patterns:
                if re.match(pattern, text):
                    return True
            
            return False
            
        except Exception as e:
            logging.error(f"Error validating plate format: {e}")
            return False
    
    def detect_plates_in_frame(self, frame) -> List[Dict]:
        """Detect all license plates in a frame"""
        try:
            # First detect vehicles using YOLO (would integrate with YOLODetector)
            # Then extract license plates from vehicle regions
            
            # Mock implementation
            plates = []
            
            # Generate 0-2 mock license plate detections
            num_plates = random.randint(0, 2)
            
            for _ in range(num_plates):
                if random.random() < 0.3:  # 30% chance per potential plate
                    plate_text = self._generate_mock_plate()
                    
                    # Generate mock bounding box
                    h, w = frame.shape[:2] if frame is not None else (480, 640)
                    plate_w = random.randint(100, 200)
                    plate_h = random.randint(30, 60)
                    x = random.randint(0, max(0, w - plate_w))
                    y = random.randint(0, max(0, h - plate_h))
                    
                    plates.append({
                        'text': plate_text,
                        'bbox': [x, y, plate_w, plate_h],
                        'confidence': random.uniform(0.6, 0.95)
                    })
            
            return plates
            
        except Exception as e:
            logging.error(f"Error detecting plates in frame: {e}")
            return []
    
    def save_plate_image(self, plate_region, plate_text, save_path):
        """Save detected license plate image"""
        try:
            if plate_region is not None and plate_text:
                cv2.imwrite(save_path, plate_region)
                logging.info(f"Plate image saved: {save_path}")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"Error saving plate image: {e}")
            return False
    
    def get_supported_languages(self):
        """Get list of supported languages"""
        return self.languages.copy()
    
    def set_confidence_threshold(self, threshold):
        """Set confidence threshold for plate detection"""
        self.confidence_threshold = threshold
        logging.info(f"ANPR confidence threshold set to {threshold}")
