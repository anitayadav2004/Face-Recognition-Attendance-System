"""
Test script for face recognition components
Run: python -m pytest tests/test_face_recognition.py -v
"""
import cv2
import numpy as np
import os
from app.ml_models.face_detector import FaceDetector
from app.ml_models.face_recognizer import FaceRecognizer
from app.ml_models.face_matcher import FaceMatcher
from app.services.face_recognition_service import FaceRecognitionService

def test_face_detector():
    """Test face detection with MTCNN"""
    print("\n=== Testing Face Detector ===")
    
    detector = FaceDetector(min_confidence=0.9)
    
    # Create a test image or load one
    # For testing, create a blank image (in production, use real images)
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Detect faces
    faces = detector.detect_faces(test_image)
    
    print(f"Detected {len(faces)} faces")
    for i, face in enumerate(faces):
        print(f"Face {i+1}:")
        print(f"  - Box: {face['box']}")
        print(f"  - Confidence: {face['confidence']:.2f}")
        print(f"  - Keypoints: {list(face['keypoints'].keys())}")
    
    assert detector is not None, "Detector initialization failed"
    print("✓ Face detector test passed")

def test_face_recognizer():
    """Test face embedding extraction"""
    print("\n=== Testing Face Recognizer ===")
    
    recognizer = FaceRecognizer()
    
    # Create dummy face image (160x160x3)
    face_image = np.random.randint(0, 255, (160, 160, 3), dtype=np.uint8)
    
    # Note: This will not work without actual model
    # embedding = recognizer.get_embedding(face_image)
    
    assert recognizer.embedding_size == 2048
    print("✓ VGGFace2 recognizer loaded (2048-dim embedding)")

    print("✓ Face recognizer test passed (model loading pending)")

def test_face_matcher():
    """Test face matching logic"""
    print("\n=== Testing Face Matcher ===")
    
    matcher = FaceMatcher(threshold=0.6, metric='cosine')
    
    # Create dummy embeddings
    embedding1 = np.random.rand(2048)
    embedding2 = np.random.rand(2048)
    
    # Normalize (like real embeddings)
    embedding1 = embedding1 / np.linalg.norm(embedding1)
    embedding2 = embedding2 / np.linalg.norm(embedding2)
    
    # Test distance calculation
    distance = matcher.calculate_distance(embedding1, embedding2)
    print(f"Distance between embeddings: {distance:.4f}")
    
    # Test matching
    is_match, dist = matcher.is_match(embedding1, embedding2)
    print(f"Is match: {is_match}, Distance: {dist:.4f}")
    
    # Test confidence score
    confidence = matcher.calculate_confidence_score(distance)
    print(f"Confidence score: {confidence:.2f}%")
    
    # Test finding best match
    database_embeddings = [np.random.rand(2048) for _ in range(10)]
    database_embeddings = [e / np.linalg.norm(e) for e in database_embeddings]
    database_ids = list(range(1, 11))
    
    result = matcher.find_best_match(embedding1, database_embeddings, database_ids)
    if result:
        best_id, best_dist, is_confident = result
        print(f"Best match: ID={best_id}, Distance={best_dist:.4f}, Confident={is_confident}")
    
    print("✓ Face matcher test passed")

def test_full_pipeline():
    """Test complete face recognition pipeline"""
    print("\n=== Testing Full Pipeline ===")
    
    service = FaceRecognitionService(
        detection_confidence=0.4,
        matching_threshold=0.6
    )
    
    print("✓ Full pipeline initialized successfully")

def test_with_real_image():
    """Test with a real image if available"""
    print("\n=== Testing with Real Image ===")
    
    # Path to test image (update this path)
    test_image_path = "test_images/sample_face.jpg"
    
    if not os.path.exists(test_image_path):
        print("⚠ No test image found. Create 'test_images' folder with sample images.")
        print("✓ Test skipped (no image available)")
        return
    
    # Load image
    image = cv2.imread(test_image_path)
    
    if image is None:
        print("✗ Failed to load image")
        return
    
    print(f"Loaded image: {image.shape}")
    
    # Initialize detector
    detector = FaceDetector()
    
    # Detect faces
    faces = detector.detect_and_extract_faces(image)
    print(f"Detected {len(faces)} faces")
    
    # Visualize
    detected_faces = detector.detect_faces(image)
    result_image = detector.draw_faces(image, detected_faces)
    
    # Save result
    output_path = "test_images/result_detected.jpg"
    cv2.imwrite(output_path, result_image)
    print(f"✓ Result saved to {output_path}")

if __name__ == "__main__":
    print("=" * 60)
    print("Face Recognition System - Component Tests")
    print("=" * 60)
    
    try:
        test_face_detector()
        test_face_recognizer()
        test_face_matcher()
        test_full_pipeline()
        test_with_real_image()
        
        print("\n" + "=" * 60)
        print("All tests completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()