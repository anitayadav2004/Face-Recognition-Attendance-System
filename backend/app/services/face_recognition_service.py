import numpy as np
from typing import List, Tuple, Optional, Dict
import cv2
import logging
from app.ml_models.face_detector import FaceDetector
from app.ml_models.face_recognizer import FaceRecognizer
from app.ml_models.face_matcher import FaceMatcher

logger = logging.getLogger(__name__)

class FaceRecognitionService:
    """
    Main service that combines face detection, recognition, and matching
    """
    
    def __init__(
        self,
        detection_confidence: float = 0.9,
        matching_threshold: float = 0.6,
        model_path: Optional[str] = None
    ):
        """
        Initialize face recognition service
        
        Args:
            detection_confidence: Minimum confidence for face detection
            matching_threshold: Distance threshold for face matching
            model_path: Path to FaceNet model
        """
        self.detector = FaceDetector(min_confidence=detection_confidence)
        self.recognizer = FaceRecognizer(model_path=model_path)
        self.matcher = FaceMatcher(threshold=matching_threshold)
        
        logger.info("Face Recognition Service initialized")
    
    def process_image_for_enrollment(self, image: np.ndarray) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """
        Process image for student enrollment
        Extract face and generate embedding
        """
        try:
            # Detect faces
            faces_data = self.detector.detect_and_extract_faces(image)
            
            if len(faces_data) == 0:
                logger.warning("No face detected in image")
                return None
            
            if len(faces_data) > 1:
                logger.warning(f"Multiple faces detected ({len(faces_data)}), using first one")
            
            # Get first face
            face_image, confidence, keypoints = faces_data[0]
            
            # FIX: Ensure face image is writable before processing
            if hasattr(face_image, 'flags') and not face_image.flags.writeable:
                face_image = np.array(face_image, copy=True)
            
            # Generate embedding
            embedding = self.recognizer.get_embedding(face_image)
            
            if embedding is None:
                logger.error("Failed to generate embedding")
                return None
            
            # FIX: Double-check embedding is writable before returning
            if hasattr(embedding, 'flags') and not embedding.flags.writeable:
                embedding = np.array(embedding, copy=True)
            
            logger.info(f"Successfully processed face with confidence {confidence:.2f}")
            return face_image, embedding
            
        except Exception as e:
            logger.error(f"Error processing image for enrollment: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def recognize_face(
        self,
        image: np.ndarray,
        database_embeddings: List[np.ndarray],
        database_ids: List[int]
    ) -> List[Dict]:
        """
        Recognize faces in image and match against database
        
        Args:
            image: Input image
            database_embeddings: List of stored embeddings
            database_ids: Corresponding student IDs
            
        Returns:
            List of recognition results with format:
            {
                'student_id': int or None,
                'confidence': float,
                'distance': float,
                'bounding_box': [x, y, w, h],
                'face_image': np.ndarray
            }
        """
        results = []
        
        try:
            # Detect and extract faces
            faces_data = self.detector.detect_and_extract_faces(image)
            
            if len(faces_data) == 0:
                logger.info("No faces detected in image")
                return results
            
            logger.info(f"Detected {len(faces_data)} faces")
            
            # Process each detected face
            for face_image, detection_conf, keypoints in faces_data:
                # Get embedding
                embedding = self.recognizer.get_embedding(face_image.copy())
                
                if embedding is None:
                    continue
                
                # Match against database
                match_result = self.matcher.find_best_match(
                    embedding,
                    database_embeddings,
                    database_ids
                )
                
                if match_result:
                    student_id, distance, is_confident = match_result
                    confidence = self.matcher.calculate_confidence_score(distance)
                    
                    results.append({
                        'student_id': student_id if is_confident else None,
                        'confidence': confidence,
                        'distance': distance,
                        'detection_confidence': detection_conf,
                        'face_image': face_image,
                        'is_match': is_confident
                    })
                else:
                    results.append({
                        'student_id': None,
                        'confidence': 0.0,
                        'distance': 999.0,
                        'detection_confidence': detection_conf,
                        'face_image': face_image,
                        'is_match': False
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Error in face recognition: {str(e)}")
            return results
    
    def visualize_detection(
        self,
        image: np.ndarray,
        save_path: Optional[str] = None
    ) -> np.ndarray:
        """
        Visualize face detection on image
        
        Args:
            image: Input image
            save_path: Path to save visualization (optional)
            
        Returns:
            Image with face bounding boxes drawn
        """
        faces = self.detector.detect_faces(image)
        result_image = self.detector.draw_faces(image, faces)
        
        if save_path:
            cv2.imwrite(save_path, result_image)
        
        return result_image