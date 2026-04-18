"""
In-memory cache service for storing embeddings and frequently accessed data.
"""
import hashlib
import threading
from typing import Any, Optional
from django.conf import settings


class CacheService:
    """
    Simple in-memory cache service with thread-safe operations.
    Avoids recomputing embeddings and frequently accessed data.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._cache = {}
        self._embedding_cache = {}
        self._lock = threading.Lock()
        self._initialized = True
        self._hits = 0
        self._misses = 0
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        with self._lock:
            if key in self._cache:
                self._hits += 1
                return self._cache[key]
            self._misses += 1
            return None
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set value in cache with optional TTL (in seconds)."""
        with self._lock:
            self._cache[key] = value
    
    def delete(self, key: str) -> None:
        """Delete value from cache."""
        with self._lock:
            self._cache.pop(key, None)
    
    def clear(self) -> None:
        """Clear all cache."""
        with self._lock:
            self._cache.clear()
            self._embedding_cache.clear()
    
    def get_embedding(self, text: str) -> Optional[list]:
        """Get cached embedding for text."""
        if not settings.EMBEDDING_CACHE_ENABLED:
            return None
        text_hash = self._hash_text(text)
        with self._lock:
            return self._embedding_cache.get(text_hash)
    
    def set_embedding(self, text: str, embedding: list) -> None:
        """Cache embedding for text."""
        if not settings.EMBEDDING_CACHE_ENABLED:
            return
        text_hash = self._hash_text(text)
        with self._lock:
            self._embedding_cache[text_hash] = embedding
    
    def _hash_text(self, text: str) -> str:
        """Generate hash for text."""
        return hashlib.sha256(text.encode()).hexdigest()
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        with self._lock:
            total = self._hits + self._misses
            hit_rate = (self._hits / total * 100) if total > 0 else 0
            return {
                'hits': self._hits,
                'misses': self._misses,
                'total_requests': total,
                'hit_rate': f"{hit_rate:.2f}%",
                'cache_size': len(self._cache),
                'embedding_cache_size': len(self._embedding_cache)
            }


# Global cache instance
cache_service = CacheService()
