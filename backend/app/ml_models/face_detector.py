import cv2
import numpy as np
from mtcnn import MTCNN
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class FaceDetector:
    """
    Face detection using MTCNN (Multi-task Cascaded Convolutional Networks)
    MTCNN is a CNN-based face detector that performs:
    1. Face detection
    2. Facial landmark detection
    3. Face alignment
    """
    
    def __init__(self, min_confidence: float = 0.9):
        """
        Initialize MTCNN face detector
        
        Args:
            min_confidence: Minimum confidence threshold for face detection (0.0-1.0)
        """
        self.detector = MTCNN()
        self.min_confidence = min_confidence
        logger.info("MTCNN Face Detector initialized")
    
    def detect_faces(self, image: np.ndarray) -> List[dict]:
        """
        Detect faces in an image using MTCNN
        
        Args:
            image: numpy array of image (BGR format from OpenCV)
            
        Returns:
            List of face dictionaries with keys:
                - box: [x, y, width, height]
                - confidence: detection confidence score
                - keypoints: facial landmarks (eyes, nose, mouth)
        """
        try:
            # Convert BGR to RGB (MTCNN expects RGB)
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            faces = self.detector.detect_faces(rgb_image)
            
            # Filter by confidence
            filtered_faces = [
                face for face in faces 
                if face['confidence'] >= self.min_confidence
            ]
            
            logger.info(f"Detected {len(filtered_faces)} faces with confidence >= {self.min_confidence}")
            return filtered_faces
            
        except Exception as e:
            logger.error(f"Error in face detection: {str(e)}")
            return []
    
    def extract_face(
        self, 
        image: np.ndarray, 
        box: List[int], 
        target_size: Tuple[int, int] = (160, 160),
        margin: int = 20
    ) -> Optional[np.ndarray]:
        """
        Extract and crop face from image with margins
        
        Args:
            image: Original image
            box: [x, y, width, height] bounding box
            target_size: Output size for face (width, height)
            margin: Pixel margin to add around face
            
        Returns:
            Cropped and resized face image
        """
        try:
            x, y, w, h = box
            
            # Add margin
            x1 = max(0, x - margin)
            y1 = max(0, y - margin)
            x2 = min(image.shape[1], x + w + margin)
            y2 = min(image.shape[0], y + h + margin)
            
            # Crop face
            face = image[y1:y2, x1:x2].copy()
            
            # Resize to target size
            face_resized = cv2.resize(face, target_size)
            
            return face_resized
            
        except Exception as e:
            logger.error(f"Error extracting face: {str(e)}")
            return None
    
    def detect_and_extract_faces(
        self, 
        image: np.ndarray,
        target_size: Tuple[int, int] = (160, 160)
    ) -> List[Tuple[np.ndarray, float, dict]]:
        """
        Detect faces and extract them in one operation
        
        Args:
            image: Input image
            target_size: Output size for faces
            
        Returns:
            List of tuples: (face_image, confidence, keypoints)
        """
        faces_data = []
        detected_faces = self.detect_faces(image)
        
        for face in detected_faces:
            face_img = self.extract_face(image, face['box'], target_size)
            if face_img is not None:
                faces_data.append((
                    face_img,
                    face['confidence'],
                    face['keypoints']
                ))
        
        return faces_data
    
    def draw_faces(self, image: np.ndarray, faces: List[dict]) -> np.ndarray:
        """
        Draw bounding boxes and keypoints on image
        
        Args:
            image: Original image
            faces: List of detected faces
            
        Returns:
            Image with drawings
        """
        image_copy = image.copy()
        
        for face in faces:
            # Draw bounding box
            x, y, w, h = face['box']
            cv2.rectangle(image_copy, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
            # Draw confidence
            confidence = face['confidence']
            cv2.putText(
                image_copy, 
                f"{confidence:.2f}", 
                (x, y-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )
            
            # Draw keypoints
            keypoints = face['keypoints']
            for key, point in keypoints.items():
                cv2.circle(image_copy, point, 2, (0, 0, 255), 2)
        
        return image_copy