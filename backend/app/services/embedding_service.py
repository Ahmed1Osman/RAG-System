"""
Embedding service for generating text embeddings.

Uses OpenRouter API for embedding generation (no local models required).
This avoids the 915MB PyTorch dependency and uses free models.
"""

from typing import List, Optional, Union

import httpx
import numpy as np

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings using OpenRouter API.
    
    Provides efficient embedding generation with:
    - Batch processing for multiple texts
    - No local model dependencies (uses API)
    - Free embedding models from OpenRouter
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> None:
        """
        Initialize the embedding service.
        
        Args:
            model_name: OpenRouter embedding model name
            api_key: OpenRouter API key (uses OPENROUTER_API_KEY env var if not provided)
        """
        self.model_name = model_name or "openai/text-embedding-3-small"
        self.embedding_dimension = 1536  # Standard embedding dimension
        self.api_key = api_key or settings.OPENROUTER_API_KEY
        self.base_url = "https://openrouter.ai/api/v1"
        
        # Initialize HTTP client
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )
        
        logger.info(
            f"Embedding service initialized with OpenRouter API. "
            f"Model: {self.model_name}, Dimension: {self.embedding_dimension}"
        )

    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text using OpenRouter API.
        
        Args:
            text: Input text to embed
            
        Returns:
            List[float]: Embedding vector
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return [0.0] * self.embedding_dimension
        
        try:
            response = self.client.post(
                "/embeddings",
                json={
                    "model": self.model_name,
                    "input": text
                }
            )
            response.raise_for_status()
            data = response.json()
            return data["data"][0]["embedding"]
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    def embed_texts(
        self,
        texts: List[str],
        batch_size: int = 2048,  # OpenRouter supports up to 2048 texts per request
        show_progress: bool = False,
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts using OpenRouter API.
        
        Args:
            texts: List of input texts
            batch_size: Batch size for processing (OpenRouter supports up to 2048)
            show_progress: Whether to show progress bar (not used with API)
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        if not texts:
            logger.warning("Empty text list provided for embedding")
            return []
        
        # Filter and track empty texts
        valid_texts = []
        empty_indices = set()
        
        for i, text in enumerate(texts):
            if text and text.strip():
                valid_texts.append(text)
            else:
                empty_indices.add(i)
                logger.warning(f"Empty text at index {i}")
        
        if not valid_texts:
            return [[0.0] * self.embedding_dimension for _ in texts]
        
        try:
            logger.info(f"Generating embeddings for {len(valid_texts)} texts via OpenRouter API")
            
            # OpenRouter API can handle batch requests
            response = self.client.post(
                "/embeddings",
                json={
                    "model": self.model_name,
                    "input": valid_texts
                }
            )
            response.raise_for_status()
            data = response.json()
            embeddings = [item["embedding"] for item in data["data"]]
            
            # Reconstruct full list with zero vectors for empty texts
            result = []
            valid_idx = 0
            
            for i in range(len(texts)):
                if i in empty_indices:
                    result.append([0.0] * self.embedding_dimension)
                else:
                    result.append(embeddings[valid_idx])
                    valid_idx += 1
            
            logger.info(f"Successfully generated {len(result)} embeddings")
            return result
            
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise

    def compute_similarity(
        self,
        embedding1: Union[List[float], np.ndarray],
        embedding2: Union[List[float], np.ndarray],
    ) -> float:
        """
        Compute cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            float: Cosine similarity score (0-1)
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Normalize vectors
        vec1_norm = vec1 / np.linalg.norm(vec1)
        vec2_norm = vec2 / np.linalg.norm(vec2)
        
        # Compute cosine similarity
        similarity = np.dot(vec1_norm, vec2_norm)
        
        return float(similarity)

    def find_most_similar(
        self,
        query_embedding: List[float],
        candidate_embeddings: List[List[float]],
        top_k: int = 5,
    ) -> List[tuple]:
        """
        Find most similar embeddings from a list of candidates.
        
        Args:
            query_embedding: Query embedding vector
            candidate_embeddings: List of candidate embeddings
            top_k: Number of top results to return
            
        Returns:
            List of tuples: (index, similarity_score)
        """
        if not candidate_embeddings:
            return []
        
        query_vec = np.array(query_embedding)
        candidate_matrix = np.array(candidate_embeddings)
        
        # Normalize
        query_norm = query_vec / np.linalg.norm(query_vec)
        candidate_norms = candidate_matrix / np.linalg.norm(
            candidate_matrix, axis=1, keepdims=True
        )
        
        # Compute similarities
        similarities = np.dot(candidate_norms, query_norm)
        
        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        return [(int(idx), float(similarities[idx])) for idx in top_indices]

    def get_model_info(self) -> dict:
        """
        Get information about the embedding service.
        
        Returns:
            dict: Model information
        """
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dimension,
            "provider": "openrouter",
        }


# Singleton instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """
    Get the global embedding service instance.
    
    Returns:
        EmbeddingService: Singleton embedding service
    """
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
