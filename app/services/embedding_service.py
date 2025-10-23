"""
Embedding service for vector similarity matching.
Uses sentence-transformers for efficient, local embedding generation.
"""
import numpy as np
from typing import List, Dict, Tuple
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating embeddings and calculating similarity scores.
    Uses sentence-transformers/all-MiniLM-L6-v2 model (384 dimensions).
    """
    
    _instance = None
    _model = None
    
    def __new__(cls):
        """Singleton pattern to avoid loading model multiple times."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the embedding model (lazy loading)."""
        if self._model is None:
            self._load_model()
    
    def _load_model(self):
        """Load the sentence transformer model."""
        try:
            from sentence_transformers import SentenceTransformer
            import torch
            logger.info("Loading sentence-transformers model: all-MiniLM-L6-v2")
            
            # Force CPU usage to avoid CUDA compatibility issues
            device = 'cpu'
            logger.info(f"Using device: {device}")
            
            self._model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device=device)
            logger.info(" Embedding model loaded successfully on CPU")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise RuntimeError(f"Could not load embedding model: {e}")
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector from text.
        
        Args:
            text: Input text to embed
            
        Returns:
            List of floats representing the embedding vector (384 dimensions)
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        try:
            # Clean and truncate text if too long (model has ~512 token limit)
            text = text.strip()
            if len(text) > 10000:  # Rough character limit
                text = text[:10000]
                logger.warning("Text truncated to 10000 characters for embedding")
            
            # Generate embedding
            embedding = self._model.encode(text, convert_to_numpy=True)
            
            # Convert to list for JSON serialization
            embedding_list = embedding.tolist()
            
            logger.debug(f"Generated embedding of dimension {len(embedding_list)}")
            return embedding_list
            
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise RuntimeError(f"Failed to generate embedding: {e}")
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        try:
            # Clean texts
            cleaned_texts = [t.strip()[:10000] if t else "" for t in texts]
            
            # Batch encode (more efficient than individual encodes)
            embeddings = self._model.encode(cleaned_texts, convert_to_numpy=True, batch_size=32)
            
            # Convert to list of lists
            embeddings_list = [emb.tolist() for emb in embeddings]
            
            logger.debug(f"Generated {len(embeddings_list)} embeddings in batch")
            return embeddings_list
            
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise RuntimeError(f"Failed to generate batch embeddings: {e}")
    
    def calculate_cosine_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Similarity score between 0 and 1 (1 = identical, 0 = completely different)
        """
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Validate dimensions
            if vec1.shape != vec2.shape:
                raise ValueError(f"Embedding dimensions don't match: {vec1.shape} vs {vec2.shape}")
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            
            # Ensure result is between 0 and 1 (handle floating point errors)
            similarity = float(np.clip(similarity, 0.0, 1.0))
            
            logger.debug(f"Calculated similarity: {similarity:.4f}")
            return similarity
            
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            raise RuntimeError(f"Failed to calculate similarity: {e}")
    
    def calculate_similarity_matrix(self, embeddings: List[List[float]]) -> np.ndarray:
        """
        Calculate pairwise similarity matrix for multiple embeddings.
        
        Args:
            embeddings: List of embedding vectors
            
        Returns:
            NxN matrix of similarity scores
        """
        if not embeddings:
            return np.array([])
        
        try:
            # Convert to numpy array
            embeddings_array = np.array(embeddings)
            
            # Calculate pairwise cosine similarities
            # Normalize embeddings
            norms = np.linalg.norm(embeddings_array, axis=1, keepdims=True)
            normalized = embeddings_array / np.maximum(norms, 1e-10)
            
            # Dot product gives cosine similarity for normalized vectors
            similarity_matrix = np.dot(normalized, normalized.T)
            
            # Clip to [0, 1] range
            similarity_matrix = np.clip(similarity_matrix, 0.0, 1.0)
            
            return similarity_matrix
            
        except Exception as e:
            logger.error(f"Error calculating similarity matrix: {e}")
            raise RuntimeError(f"Failed to calculate similarity matrix: {e}")
    
    def find_most_similar(
        self, 
        query_embedding: List[float], 
        candidate_embeddings: List[List[float]], 
        top_k: int = 5
    ) -> List[Tuple[int, float]]:
        """
        Find most similar embeddings to a query embedding.
        
        Args:
            query_embedding: Query embedding vector
            candidate_embeddings: List of candidate embedding vectors
            top_k: Number of top matches to return
            
        Returns:
            List of (index, similarity_score) tuples, sorted by similarity (descending)
        """
        if not candidate_embeddings:
            return []
        
        try:
            # Calculate similarities
            similarities = [
                self.calculate_cosine_similarity(query_embedding, cand_emb)
                for cand_emb in candidate_embeddings
            ]
            
            # Get top-k indices
            indexed_similarities = list(enumerate(similarities))
            indexed_similarities.sort(key=lambda x: x[1], reverse=True)
            
            top_matches = indexed_similarities[:top_k]
            
            logger.debug(f"Found top {len(top_matches)} matches out of {len(candidate_embeddings)} candidates")
            return top_matches
            
        except Exception as e:
            logger.error(f"Error finding most similar: {e}")
            raise RuntimeError(f"Failed to find most similar: {e}")
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings produced by this service."""
        return 384  # all-MiniLM-L6-v2 produces 384-dimensional embeddings


# Singleton instance
embedding_service = EmbeddingService()
