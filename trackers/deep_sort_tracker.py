import logging
import random
import uuid
from typing import List, Dict, Any
import numpy as np

class DeepSortTracker:
    """Mock DeepSort tracker for stable object tracking"""
    
    def __init__(self, max_age=30, min_hits=3, iou_threshold=0.3):
        self.max_age = max_age  # Maximum age before deleting track
        self.min_hits = min_hits  # Minimum hits before confirming track
        self.iou_threshold = iou_threshold  # IoU threshold for association
        
        self.tracks = {}  # Active tracks
        self.track_id_counter = 0
        self.frame_count = 0
        
        logging.info("DeepSortTracker initialized (mock implementation)")
    
    def update(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Update tracker with new detections
        
        Args:
            detections: List of detection dictionaries
            
        Returns:
            List of tracked objects with track IDs
        """
        self.frame_count += 1
        tracked_objects = []
        
        try:
            # Associate detections with existing tracks
            matched_tracks, unmatched_detections = self._associate_detections(detections)
            
            # Update matched tracks
            for track_id, detection in matched_tracks.items():
                self._update_track(track_id, detection)
                track = self.tracks[track_id]
                
                if track['hits'] >= self.min_hits:
                    tracked_object = detection.copy()
                    tracked_object['track_id'] = track_id
                    tracked_objects.append(tracked_object)
            
            # Create new tracks for unmatched detections
            for detection in unmatched_detections:
                track_id = self._create_new_track(detection)
                track = self.tracks[track_id]
                
                if track['hits'] >= self.min_hits:
                    tracked_object = detection.copy()
                    tracked_object['track_id'] = track_id
                    tracked_objects.append(tracked_object)
            
            # Remove old tracks
            self._remove_old_tracks()
            
            logging.debug(f"Tracker updated: {len(tracked_objects)} active tracks")
            
        except Exception as e:
            logging.error(f"Error updating tracker: {e}")
        
        return tracked_objects
    
    def _associate_detections(self, detections):
        """Associate detections with existing tracks using IoU"""
        matched_tracks = {}
        unmatched_detections = detections.copy()
        
        try:
            for detection in detections:
                best_match = None
                best_iou = 0
                
                # Find best matching track
                for track_id, track in self.tracks.items():
                    if track['class'] == detection.get('class'):
                        iou = self._calculate_iou(detection['bbox'], track['bbox'])
                        
                        if iou > self.iou_threshold and iou > best_iou:
                            best_iou = iou
                            best_match = track_id
                
                # Match detection to track
                if best_match is not None:
                    matched_tracks[best_match] = detection
                    unmatched_detections.remove(detection)
            
        except Exception as e:
            logging.error(f"Error associating detections: {e}")
        
        return matched_tracks, unmatched_detections
    
    def _calculate_iou(self, bbox1, bbox2):
        """Calculate Intersection over Union (IoU) between two bounding boxes"""
        try:
            x1, y1, w1, h1 = bbox1
            x2, y2, w2, h2 = bbox2
            
            # Calculate intersection
            xi1 = max(x1, x2)
            yi1 = max(y1, y2)
            xi2 = min(x1 + w1, x2 + w2)
            yi2 = min(y1 + h1, y2 + h2)
            
            if xi2 <= xi1 or yi2 <= yi1:
                return 0
            
            intersection = (xi2 - xi1) * (yi2 - yi1)
            
            # Calculate union
            area1 = w1 * h1
            area2 = w2 * h2
            union = area1 + area2 - intersection
            
            if union == 0:
                return 0
            
            return intersection / union
            
        except Exception as e:
            logging.error(f"Error calculating IoU: {e}")
            return 0
    
    def _update_track(self, track_id, detection):
        """Update existing track with new detection"""
        try:
            track = self.tracks[track_id]
            
            # Update track properties
            track['bbox'] = detection['bbox']
            track['confidence'] = detection['confidence']
            track['hits'] += 1
            track['age'] = 0
            track['last_update'] = self.frame_count
            
            # Update track history for velocity estimation
            track['history'].append({
                'bbox': detection['bbox'],
                'frame': self.frame_count
            })
            
            # Keep only recent history
            if len(track['history']) > 10:
                track['history'] = track['history'][-10:]
            
        except Exception as e:
            logging.error(f"Error updating track {track_id}: {e}")
    
    def _create_new_track(self, detection):
        """Create new track for unmatched detection"""
        try:
            self.track_id_counter += 1
            track_id = f"track_{self.track_id_counter}"
            
            self.tracks[track_id] = {
                'track_id': track_id,
                'class': detection.get('class'),
                'bbox': detection['bbox'],
                'confidence': detection['confidence'],
                'hits': 1,
                'age': 0,
                'created_frame': self.frame_count,
                'last_update': self.frame_count,
                'history': [{
                    'bbox': detection['bbox'],
                    'frame': self.frame_count
                }]
            }
            
            logging.debug(f"New track created: {track_id}")
            return track_id
            
        except Exception as e:
            logging.error(f"Error creating new track: {e}")
            return f"track_{uuid.uuid4().hex[:8]}"
    
    def _remove_old_tracks(self):
        """Remove tracks that haven't been updated for too long"""
        try:
            tracks_to_remove = []
            
            for track_id, track in self.tracks.items():
                track['age'] += 1
                
                if track['age'] > self.max_age:
                    tracks_to_remove.append(track_id)
            
            for track_id in tracks_to_remove:
                del self.tracks[track_id]
                logging.debug(f"Track removed: {track_id}")
                
        except Exception as e:
            logging.error(f"Error removing old tracks: {e}")
    
    def get_track_velocity(self, track_id):
        """Calculate velocity of a track based on history"""
        try:
            if track_id not in self.tracks:
                return None
            
            track = self.tracks[track_id]
            history = track['history']
            
            if len(history) < 2:
                return None
            
            # Calculate velocity based on last two positions
            current = history[-1]
            previous = history[-2]
            
            dx = current['bbox'][0] - previous['bbox'][0]
            dy = current['bbox'][1] - previous['bbox'][1]
            dt = current['frame'] - previous['frame']
            
            if dt == 0:
                return None
            
            velocity = {
                'vx': dx / dt,
                'vy': dy / dt,
                'speed': np.sqrt(dx*dx + dy*dy) / dt
            }
            
            return velocity
            
        except Exception as e:
            logging.error(f"Error calculating velocity for track {track_id}: {e}")
            return None
    
    def predict_next_position(self, track_id):
        """Predict next position of a track"""
        try:
            velocity = self.get_track_velocity(track_id)
            if velocity is None:
                return None
            
            track = self.tracks[track_id]
            current_bbox = track['bbox']
            
            # Simple linear prediction
            predicted_bbox = [
                current_bbox[0] + velocity['vx'],
                current_bbox[1] + velocity['vy'],
                current_bbox[2],  # width remains same
                current_bbox[3]   # height remains same
            ]
            
            return predicted_bbox
            
        except Exception as e:
            logging.error(f"Error predicting position for track {track_id}: {e}")
            return None
    
    def get_active_tracks(self):
        """Get all currently active tracks"""
        active_tracks = []
        
        for track_id, track in self.tracks.items():
            if track['hits'] >= self.min_hits:
                active_tracks.append({
                    'track_id': track_id,
                    'class': track['class'],
                    'bbox': track['bbox'],
                    'confidence': track['confidence'],
                    'age': track['age'],
                    'hits': track['hits']
                })
        
        return active_tracks
    
    def get_track_info(self, track_id):
        """Get detailed information about a specific track"""
        if track_id in self.tracks:
            return self.tracks[track_id].copy()
        return None
    
    def reset_tracker(self):
        """Reset tracker state"""
        self.tracks = {}
        self.track_id_counter = 0
        self.frame_count = 0
        logging.info("Tracker reset")
    
    def get_stats(self):
        """Get tracker statistics"""
        return {
            'active_tracks': len(self.tracks),
            'total_tracks_created': self.track_id_counter,
            'frame_count': self.frame_count,
            'confirmed_tracks': len([t for t in self.tracks.values() if t['hits'] >= self.min_hits])
        }
