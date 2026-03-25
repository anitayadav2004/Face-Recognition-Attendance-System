import numpy as np
from typing import List, Tuple, Optional
import logging
from scipy.spatial.distance import cosine, euclidean

logger = logging.getLogger(__name__)

class FaceMatcher:
    """
    Face matching using embedding similarity
    Supports multiple distance metrics:
    - Cosine distance (default): measures angle between vectors
    - Euclidean distance: measures straight-line distance
    """
    
    def __init__(
        self, 
        threshold: float = 0.6,
        metric: str = 'cosine'
    ):
        """
        Initialize face matcher
        
        Args:
            threshold: Distance threshold for positive match (lower = stricter)
                      Cosine: 0.4-0.6 typical, Euclidean: 0.8-1.2 typical
            metric: Distance metric ('cosine' or 'euclidean')
        """
        self.threshold = threshold
        self.metric = metric
        logger.info(f"Face Matcher initialized with {metric} distance, threshold={threshold}")
    
    def calculate_distance(
        self, 
        embedding1: np.ndarray, 
        embedding2: np.ndarray
    ) -> float:
        """
        Calculate distance between two face embeddings
        
        Args:
            embedding1: First face embedding
            embedding2: Second face embedding
            
        Returns:
            Distance score (lower = more similar)
        """
        if self.metric == 'cosine':
            return cosine(embedding1, embedding2)
        elif self.metric == 'euclidean':
            return euclidean(embedding1, embedding2)
        else:
            raise ValueError(f"Unknown metric: {self.metric}")
    
    def is_match(
        self, 
        embedding1: np.ndarray, 
        embedding2: np.ndarray
    ) -> Tuple[bool, float]:
        """
        Check if two embeddings match
        
        Args:
            embedding1: First face embedding
            embedding2: Second face embedding
            
        Returns:
            Tuple of (is_match, distance)
        """
        distance = self.calculate_distance(embedding1, embedding2)
        is_match = distance < self.threshold
        
        return is_match, distance
    
    def find_best_match(
        self,
        query_embedding: np.ndarray,
        database_embeddings: List[np.ndarray],
        database_ids: List[int]
    ) -> Optional[Tuple[int, float, bool]]:
        """
        Find best matching face from database
        
        Args:
            query_embedding: Embedding of face to match
            database_embeddings: List of stored embeddings
            database_ids: List of corresponding IDs
            
        Returns:
            Tuple of (best_match_id, distance, is_confident_match) or None
        """
        if len(database_embeddings) == 0:
            return None
        
        # Calculate distances to all database embeddings
        distances = [
            self.calculate_distance(query_embedding, db_emb)
            for db_emb in database_embeddings
        ]
        
        # Find minimum distance
        min_distance_idx = np.argmin(distances)
        min_distance = distances[min_distance_idx]
        best_match_id = database_ids[min_distance_idx]
        
        # Check if it's a confident match
        is_confident = min_distance < self.threshold
        
        logger.info(
            f"Best match: ID={best_match_id}, "
            f"distance={min_distance:.4f}, "
            f"confident={is_confident}"
        )
        
        return best_match_id, min_distance, is_confident
    
    def find_top_k_matches(
        self,
        query_embedding: np.ndarray,
        database_embeddings: List[np.ndarray],
        database_ids: List[int],
        k: int = 5
    ) -> List[Tuple[int, float]]:
        """
        Find top K matching faces from database
        
        Args:
            query_embedding: Embedding of face to match
            database_embeddings: List of stored embeddings
            database_ids: List of corresponding IDs
            k: Number of top matches to return
            
        Returns:
            List of tuples (id, distance) sorted by distance
        """
        if len(database_embeddings) == 0:
            return []
        
        # Calculate all distances
        distances = [
            (database_ids[i], self.calculate_distance(query_embedding, db_emb))
            for i, db_emb in enumerate(database_embeddings)
        ]
        
        # Sort by distance and return top k
        distances.sort(key=lambda x: x[1])
        return distances[:k]
    
    def calculate_confidence_score(self, distance: float) -> float:
        """
        Convert distance to confidence score (0-100%)
        
        Args:
            distance: Distance between embeddings
            
        Returns:
            Confidence score as percentage
        """
        # Map distance to confidence (inverse relationship)
        # Lower distance = higher confidence
        if distance <= 0:
            return 100.0
        
        # For cosine distance (0-2 range)
        if self.metric == 'cosine':
            confidence = max(0, (1 - distance) * 100)
        # For euclidean distance
        else:
            confidence = max(0, (2 - distance) * 50)
        
        return min(100.0, confidence)