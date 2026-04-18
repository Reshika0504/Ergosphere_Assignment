"""
Embedding service for generating and managing text embeddings.
Uses sentence-transformers when available and a deterministic hashing fallback
when model loading or downloads are unavailable.
"""
import hashlib
import logging
import numpy as np
from typing import List, Optional
from django.conf import settings
from .cache import cache_service

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings using sentence-transformers
    with optional caching and batch processing.
    """
    
    _instance = None
    _model = None
    _dimension = None
    _model_load_attempted = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._model is None and not self._model_load_attempted:
            self._load_model()
    
    def _load_model(self):
        """Load the embedding model."""
        self._model_load_attempted = True
        if not getattr(settings, "ENABLE_TRANSFORMER_EMBEDDINGS", True):
            self._model = None
            self._dimension = 384
            logger.info("Transformer embeddings disabled; using deterministic fallback embeddings.")
            return
        try:
            from sentence_transformers import SentenceTransformer
            model_name = settings.EMBEDDING_MODEL
            device = settings.EMBEDDING_DEVICE
            cache_folder = getattr(settings, "HF_CACHE_DIR", None)
            self._model = SentenceTransformer(model_name, device=device, cache_folder=cache_folder)
            self._dimension = self._model.get_sentence_embedding_dimension()
            logger.info(f"Loaded embedding model: {model_name}, dimension: {self._dimension}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self._model = None
            self._dimension = 384
    
    @property
    def dimension(self) -> int:
        """Get embedding dimension."""
        if self._dimension is None:
            self._load_model()
        return self._dimension or 384
    
    def get_embedding(self, text: str) -> Optional[List[float]]:
        """
        Get embedding for a single text.
        Uses cache to avoid recomputing.
        """
        # Check cache first
        cached = cache_service.get_embedding(text)
        if cached is not None:
            return cached
        
        if self._model is None:
            return self._fallback_embedding(text)
        
        try:
            embedding = self._model.encode(text, convert_to_numpy=True)
            embedding_list = embedding.tolist()
            
            # Cache the result
            cache_service.set_embedding(text, embedding_list)
            
            return embedding_list
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return self._fallback_embedding(text)
    
    def get_embeddings_batch(self, texts: List[str], show_progress: bool = False) -> List[List[float]]:
        """
        Get embeddings for multiple texts efficiently.
        Uses batch processing for better performance.
        """
        if self._model is None:
            return [self._fallback_embedding(text) for text in texts]
        
        # Check cache for each text
        embeddings = []
        uncached_indices = []
        uncached_texts = []
        
        for i, text in enumerate(texts):
            cached = cache_service.get_embedding(text)
            if cached is not None:
                embeddings.append(cached)
            else:
                embeddings.append(None)
                uncached_indices.append(i)
                uncached_texts.append(text)
        
        if not uncached_texts:
            return embeddings
        
        try:
            # Batch encode uncached texts
            batch_embeddings = self._model.encode(
                uncached_texts,
                batch_size=32,
                show_progress_bar=show_progress,
                convert_to_numpy=True
            )
            
            # Store in results and cache
            for i, idx in enumerate(uncached_indices):
                embedding_list = batch_embeddings[i].tolist()
                embeddings[idx] = embedding_list
                cache_service.set_embedding(uncached_texts[i], embedding_list)
            
            return embeddings
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            return [self._fallback_embedding(text) for text in texts]

    def _fallback_embedding(self, text: str) -> List[float]:
        """
        Deterministic local embedding fallback based on token hashing.
        Keeps retrieval functional even when transformer weights are unavailable.
        """
        vector = np.zeros(self.dimension, dtype=np.float32)
        tokens = [token for token in text.lower().split() if token]
        if not tokens:
            return vector.tolist()

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[bucket] += sign

        norm = np.linalg.norm(vector)
        if norm:
            vector /= norm
        embedding_list = vector.tolist()
        cache_service.set_embedding(text, embedding_list)
        return embedding_list
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Compute cosine similarity between two embeddings.
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    def find_most_similar(
        self, 
        query_embedding: List[float], 
        corpus_embeddings: List[List[float]], 
        top_k: int = 5
    ) -> List[tuple]:
        """
        Find most similar embeddings to the query.
        Returns list of (index, similarity_score) tuples.
        """
        similarities = []
        
        for i, embedding in enumerate(corpus_embeddings):
            if embedding is not None:
                score = self.compute_similarity(query_embedding, embedding)
                similarities.append((i, score))
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]


# Global embedding service instance
embedding_service = EmbeddingService()
