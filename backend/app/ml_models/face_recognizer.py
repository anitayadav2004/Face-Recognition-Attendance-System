
import numpy as np
import tensorflow as tf
from keras.models import load_model
from typing import Optional, List
import os
import logging

logger = logging.getLogger(__name__)

class FaceRecognizer:
    """
    Face recognition using FaceNet architecture
    FaceNet uses a deep CNN to map face images to a 128-dimensional embedding space
    where distances correspond to face similarity
    
    Architecture:
    - Input: 160x160x3 face image
    - Multiple convolutional layers with batch normalization
    - Inception-style blocks
    - Output: 128-dimensional embedding vector (L2 normalized)
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.embedding_size = 128
        
        # Auto-load default model if none provided
        if model_path is None:
            model_path = "app/ml_models/models/facenet_keras.h5"
        
        if os.path.exists(model_path):
            self.load_model(model_path)
        else:
            logger.error(f"❌ Model file not found: {model_path}")
            self.model = None

        
    def load_model(self, model_path: str):
        """Load pre-trained FaceNet model"""
        try:
            self.model = load_model(model_path, compile=False)
            logger.info(f"FaceNet model loaded from {model_path}")
        except Exception as e:
            logger.error(f"Error loading model: {str(e)}")
    
    def preprocess_face(self, face_image: np.ndarray) -> np.ndarray:
        """
        Preprocess face image for FaceNet
        
        Args:
            face_image: Face image (160x160x3)
            
        Returns:
            Preprocessed face ready for model input
        """
        # Make a writable copy of the array to avoid read-only issues
        face = face_image.copy().astype('float32')
        
        # Standardize pixel values (zero mean, unit variance)
        mean = face.mean()
        std = face.std()
        
        if std > 0:
            face = (face - mean) / std
        else:
            # If std is 0, just subtract mean
            face = face - mean
        
        # Expand dimensions for batch processing
        face = np.expand_dims(face, axis=0)
        
        return face
    
    def get_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract 128-dimensional embedding from face image
        
        Args:
            face_image: Face image (160x160x3)
            
        Returns:
            128-dimensional embedding vector (L2 normalized)
        """
        if self.model is None:
            logger.error("Model not loaded. Cannot generate embedding.")
            return None
        
        try:
            # Validate input shape
            if face_image.shape != (160, 160, 3):
                logger.error(
                    f"Invalid face image shape: {face_image.shape}. "
                    f"Expected (160, 160, 3)"
                )
                return None
            
            # Preprocess the face
            face = self.preprocess_face(face_image)
            
            # Generate embedding
            embedding = self.model.predict(face, verbose=0)[0]
            
            # L2 normalize the embedding
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            else:
                logger.warning("Embedding has zero norm. Returning unnormalized embedding.")
            
            return embedding
            
        except ValueError as ve:
            logger.error(f"ValueError in get_embedding: {str(ve)}")
            return None
        except Exception as e:
            logger.error(f"Error getting embedding: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def get_embeddings_batch(self, face_images: List[np.ndarray]) -> List[np.ndarray]:
        """
        Get embeddings for multiple faces in one batch (faster than individual calls)
        
        Args:
            face_images: List of face images (each 160x160x3)
            
        Returns:
            List of embedding vectors
        """
        if self.model is None:
            logger.error("Model not loaded. Cannot generate embeddings.")
            return []
        
        if len(face_images) == 0:
            return []
        
        try:
            # Preprocess all faces
            faces_list = []
            for i, face in enumerate(face_images):
                # Validate shape
                if face.shape != (160, 160, 3):
                    logger.warning(
                        f"Face {i} has invalid shape {face.shape}, skipping"
                    )
                    continue
                
                # Preprocess and remove batch dimension
                preprocessed = self.preprocess_face(face)
                faces_list.append(preprocessed[0])
            
            if len(faces_list) == 0:
                logger.error("No valid faces to process")
                return []
            
            # Stack into batch
            faces_batch = np.array(faces_list)
            
            # Get embeddings in batch
            embeddings = self.model.predict(faces_batch, verbose=0)
            
            # L2 normalize each embedding
            embeddings_normalized = []
            for emb in embeddings:
                norm = np.linalg.norm(emb)
                if norm > 0:
                    embeddings_normalized.append(emb / norm)
                else:
                    logger.warning("Found embedding with zero norm")
                    embeddings_normalized.append(emb)
            
            return embeddings_normalized
            
        except Exception as e:
            logger.error(f"Error in batch embedding: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    def compare_embeddings(
        self, 
        embedding1: np.ndarray, 
        embedding2: np.ndarray
    ) -> float:
        """
        Calculate cosine distance between two embeddings
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            Distance (0 = identical, 2 = opposite)
        """
        try:
            # Cosine distance = 1 - cosine similarity
            dot_product = np.dot(embedding1, embedding2)
            distance = 1 - dot_product
            return float(distance)
        except Exception as e:
            logger.error(f"Error comparing embeddings: {str(e)}")
            return 999.0  # Return large distance on error