"""
Vector store service for managing embeddings using FAISS or ChromaDB.
"""
import os
import json
import pickle
import logging
import numpy as np
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from django.conf import settings
from .embedding import embedding_service

logger = logging.getLogger(__name__)


class VectorStoreService:
    """
    Service for managing vector storage and similarity search.
    Supports FAISS and ChromaDB backends.
    """
    
    _instance = None
    _index = None
    _chunk_metadata = []
    _chunk_id_to_book = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._store_type = settings.VECTOR_STORE_TYPE
        self._store_path = Path(settings.VECTOR_STORE_PATH)
        self._store_path.mkdir(parents=True, exist_ok=True)
        self._load_index()
        self._initialized = True
    
    def _load_index(self):
        """Load existing index from disk if available."""
        index_file = self._store_path / f"index_{self._store_type}.bin"
        metadata_file = self._store_path / "metadata.json"
        
        if index_file.exists() and metadata_file.exists():
            try:
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                    self._chunk_metadata = metadata.get('chunks', [])
                    self._chunk_id_to_book = metadata.get('chunk_id_to_book', {})
                
                if self._store_type == 'faiss':
                    import faiss
                    self._index = faiss.read_index(str(index_file))
                elif self._store_type == 'chromadb':
                    import chromadb
                    self._chroma_client = chromadb.PersistentClient(path=str(self._store_path))
                    self._collection = self._chroma_client.get_collection("book_chunks")
                
                logger.info(f"Loaded existing {self._store_type} index with {len(self._chunk_metadata)} chunks")
            except Exception as e:
                logger.warning(f"Could not load existing index: {e}")
                self._create_new_index()
        else:
            self._create_new_index()
    
    def _create_new_index(self):
        """Create a new empty index."""
        self._chunk_metadata = []
        self._chunk_id_to_book = {}
        
        if self._store_type == 'faiss':
            dimension = embedding_service.dimension
            self._index = None  # Will be created when first chunk is added
        
        logger.info(f"Created new {self._store_type} index")
    
    def _save_index(self):
        """Save index and metadata to disk."""
        metadata_file = self._store_path / "metadata.json"
        
        metadata = {
            'chunks': self._chunk_metadata,
            'chunk_id_to_book': self._chunk_id_to_book
        }
        
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f)
        
        if self._store_type == 'faiss' and self._index is not None:
            index_file = self._store_path / f"index_{self._store_type}.bin"
            import faiss
            faiss.write_index(self._index, str(index_file))
        
        logger.info(f"Saved index with {len(self._chunk_metadata)} chunks")
    
    def add_chunks(self, chunks: List[Dict], embeddings: List[List[float]]) -> bool:
        """
        Add chunks with their embeddings to the vector store.
        
        Args:
            chunks: List of dicts with 'id', 'book_id', 'content', 'chunk_index'
            embeddings: List of embedding vectors
            
        Returns:
            bool: True if successful
        """
        if len(chunks) != len(embeddings):
            logger.error("Number of chunks must match number of embeddings")
            return False
        
        if not chunks:
            return True
        
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        if self._store_type == 'faiss':
            return self._add_to_faiss(chunks, embeddings_array)
        elif self._store_type == 'chromadb':
            return self._add_to_chroma(chunks, embeddings_array)
        
        return False
    
    def _add_to_faiss(self, chunks: List[Dict], embeddings: np.ndarray) -> bool:
        """Add chunks to FAISS index."""
        import faiss
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        
        if self._index is None:
            dimension = embeddings.shape[1]
            self._index = faiss.IndexFlatIP(dimension)  # Inner product for cosine sim
        
        self._index.add(embeddings)
        
        for chunk in chunks:
            chunk_id = str(chunk['id'])
            self._chunk_metadata.append({
                'id': chunk_id,
                'book_id': chunk['book_id'],
                'content': chunk['content'],
                'chunk_index': chunk['chunk_index']
            })
            self._chunk_id_to_book[chunk_id] = chunk['book_id']
        
        self._save_index()
        return True
    
    def _add_to_chroma(self, chunks: List[Dict], embeddings: np.ndarray) -> bool:
        """Add chunks to ChromaDB collection."""
        import chromadb
        
        if not hasattr(self, '_chroma_client'):
            self._chroma_client = chromadb.PersistentClient(path=str(self._store_path))
            self._collection = self._chroma_client.get_or_create_collection("book_chunks")
        
        ids = [str(chunk['id']) for chunk in chunks]
        documents = [chunk['content'] for chunk in chunks]
        metadatas = [
            {'book_id': chunk['book_id'], 'chunk_index': chunk['chunk_index']}
            for chunk in chunks
        ]
        
        self._collection.add(
            ids=ids,
            embeddings=embeddings.tolist(),
            documents=documents,
            metadatas=metadatas
        )
        
        for chunk in chunks:
            chunk_id = str(chunk['id'])
            self._chunk_metadata.append({
                'id': chunk_id,
                'book_id': chunk['book_id'],
                'content': chunk['content'],
                'chunk_index': chunk['chunk_index']
            })
            self._chunk_id_to_book[chunk_id] = chunk['book_id']
        
        self._save_index()
        return True
    
    def search(
        self, 
        query_embedding: List[float], 
        top_k: int = 5,
        book_id: Optional[int] = None
    ) -> List[Dict]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: The query embedding vector
            top_k: Number of results to return
            book_id: Optional filter by book ID
            
        Returns:
            List of dicts with chunk info and similarity scores
        """
        if not self._chunk_metadata:
            return []
        
        if self._store_type == 'faiss':
            return self._search_faiss(query_embedding, top_k, book_id)
        elif self._store_type == 'chromadb':
            return self._search_chroma(query_embedding, top_k, book_id)
        
        return []
    
    def _search_faiss(
        self, 
        query_embedding: List[float], 
        top_k: int,
        book_id: Optional[int]
    ) -> List[Dict]:
        """Search using FAISS index."""
        if self._index is None or self._index.ntotal == 0:
            return []
        
        query_vec = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query_vec)
        
        # Search with extra results to account for filtering
        search_k = min(top_k * 3, self._index.ntotal)
        distances, indices = self._index.search(query_vec, search_k)
        
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self._chunk_metadata):
                continue
            
            chunk_info = self._chunk_metadata[idx]
            
            if book_id is not None and chunk_info['book_id'] != book_id:
                continue
            
            results.append({
                'chunk_id': chunk_info['id'],
                'book_id': chunk_info['book_id'],
                'content': chunk_info['content'],
                'chunk_index': chunk_info['chunk_index'],
                'similarity': float(dist)
            })
            
            if len(results) >= top_k:
                break
        
        return results
    
    def _search_chroma(
        self, 
        query_embedding: List[float], 
        top_k: int,
        book_id: Optional[int]
    ) -> List[Dict]:
        """Search using ChromaDB collection."""
        if not hasattr(self, '_collection'):
            return []
        
        where_filter = {'book_id': book_id} if book_id is not None else None
        
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=['distances', 'metadatas', 'documents']
        )
        
        chunks = []
        if results['ids'] and results['ids'][0]:
            for i, chunk_id in enumerate(results['ids'][0]):
                chunks.append({
                    'chunk_id': chunk_id,
                    'book_id': results['metadatas'][0][i]['book_id'],
                    'content': results['documents'][0][i],
                    'chunk_index': results['metadatas'][0][i]['chunk_index'],
                    'similarity': 1 - results['distances'][0][i]  # Convert distance to similarity
                })
        
        return chunks
    
    def delete_book_chunks(self, book_id: int) -> bool:
        """Delete all chunks for a book from the vector store."""
        # For simplicity, rebuild index without the book's chunks
        # In production, you'd want more efficient deletion
        remaining_chunks = [
            chunk for chunk in self._chunk_metadata
            if chunk['book_id'] != book_id
        ]
        
        if len(remaining_chunks) == len(self._chunk_metadata):
            return True  # No chunks to delete
        
        self._create_new_index()
        rebuilt_chunks = []
        rebuilt_embeddings = []
        
        if remaining_chunks:
            for chunk in remaining_chunks:
                embedding = embedding_service.get_embedding(chunk['content'])
                if embedding:
                    rebuilt_chunks.append(chunk)
                    rebuilt_embeddings.append(embedding)
            if rebuilt_chunks:
                self.add_chunks(rebuilt_chunks, rebuilt_embeddings)
                return True
        
        self._save_index()
        return True
    
    def get_stats(self) -> Dict:
        """Get vector store statistics."""
        return {
            'total_chunks': len(self._chunk_metadata),
            'store_type': self._store_type,
            'index_size_bytes': self._get_index_size()
        }
    
    def _get_index_size(self) -> int:
        """Get approximate size of index in bytes."""
        if self._store_type == 'faiss' and self._index is not None:
            return self._index.ntotal * self._index.d * 4
        return 0


# Global vector store service instance
vector_store_service = VectorStoreService()
