"""
Interactive test script with real images
Place test images in 'test_images' folder
"""
import sys
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import cv2
import os
from app.services.face_recognition_service import FaceRecognitionService

def main():
    print("=" * 60)
    print("Face Recognition Interactive Test")
    print("=" * 60)
    
    # Initialize service
    service = FaceRecognitionService()
    
    # Test image folder
    test_folder = "test_images"
    if not os.path.exists(test_folder):
        os.makedirs(test_folder)
        print(f"Created {test_folder} folder")
        print(f"Please add test images to this folder and run again")
        return
    
    # Get all images
    image_files = [f for f in os.listdir(test_folder) 
                   if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    
    if not image_files:
        print(f"No images found in {test_folder}")
        return
    
    print(f"\nFound {len(image_files)} images")
    
    # Process each image
    for img_file in image_files:
        print(f"\n{'='*60}")
        print(f"Processing: {img_file}")
        print(f"{'='*60}")
        
        img_path = os.path.join(test_folder, img_file)
        image = cv2.imread(img_path)
        
        if image is None:
            print(f"Failed to load {img_file}")
            continue
        
        print(f"Image size: {image.shape}")
        
        # Detect faces
        faces = service.detector.detect_faces(image)
        print(f"Detected {len(faces)} faces")
        
        for i, face in enumerate(faces):
            print(f"\nFace {i+1}:")
            print(f"  Bounding box: {face['box']}")
            print(f"  Confidence: {face['confidence']:.2f}")
        
        # Visualize and save
        result_img = service.visualize_detection(image)
        output_path = os.path.join(test_folder, f"result_{img_file}")
        cv2.imwrite(output_path, result_img)
        print(f"\n✓ Result saved to {output_path}")
        
        # Extract faces for enrollment
        faces_data = service.detector.detect_and_extract_faces(image)
        for i, (face_img, conf, keypoints) in enumerate(faces_data):
            face_output = os.path.join(test_folder, f"face_{i}_{img_file}")
            cv2.imwrite(face_output, face_img)
            print(f"✓ Extracted face saved to {face_output}")
    
    print("\n" + "=" * 60)
    print("Testing complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()