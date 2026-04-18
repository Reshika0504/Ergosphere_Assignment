"""
Text chunking utilities for splitting book content into semantic chunks.
"""
import re
from typing import List, Tuple
from django.conf import settings


class TextChunker:
    """
    Smart text chunker that splits content while preserving semantic meaning.
    
    Features:
    - Configurable chunk size (in tokens/words)
    - Overlap between chunks
    - Sentence boundary awareness
    - Paragraph preservation
    """
    
    def __init__(self, chunk_size: int = None, overlap: int = None):
        self.chunk_size = chunk_size or getattr(settings, 'CHUNK_SIZE', 400)
        self.overlap = overlap or getattr(settings, 'CHUNK_OVERLAP', 50)
    
    def count_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation)."""
        # Simple approximation: ~4 chars per token
        return len(text) // 4
    
    def split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Common sentence endings
        sentence_endings = r'(?<=[.!?])\s+'
        sentences = re.split(sentence_endings, text)
        return [s.strip() for s in sentences if s.strip()]
    
    def split_into_paragraphs(self, text: str) -> List[str]:
        """Split text into paragraphs."""
        paragraphs = re.split(r'\n\s*\n', text)
        return [p.strip() for p in paragraphs if p.strip()]
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.
        Attempts to respect sentence boundaries.
        """
        if not text:
            return []
        
        chunks = []
        sentences = self.split_into_sentences(text)
        
        if not sentences:
            return [text]
        
        current_chunk = []
        current_size = 0
        target_size = self.chunk_size
        
        for sentence in sentences:
            sentence_size = self.count_tokens(sentence)
            
            # If single sentence is larger than chunk size, split it
            if sentence_size > target_size:
                if current_chunk:
                    chunks.append(' '.join(current_chunk))
                    current_chunk = current_chunk[-min(self.overlap, len(current_chunk)):]
                    current_size = sum(self.count_tokens(s) for s in current_chunk)
                
                # Split long sentence by words
                words = sentence.split()
                temp_chunk = []
                temp_size = 0
                
                for word in words:
                    word_size = self.count_tokens(word) + 1
                    if temp_size + word_size > target_size:
                        if temp_chunk:
                            chunks.append(' '.join(temp_chunk))
                        temp_chunk = temp_chunk[-min(self.overlap, len(temp_chunk)):]
                        temp_size = sum(self.count_tokens(w) for w in temp_chunk)
                    temp_chunk.append(word)
                    temp_size += word_size
                
                if temp_chunk:
                    current_chunk = temp_chunk
                    current_size = temp_size
            else:
                # Check if adding this sentence would exceed chunk size
                if current_size + sentence_size > target_size and current_chunk:
                    chunks.append(' '.join(current_chunk))
                    
                    # Start new chunk with overlap
                    overlap_sentences = current_chunk[-min(self.overlap // 10, len(current_chunk)):]
                    current_chunk = overlap_sentences + [sentence]
                    current_size = sum(self.count_tokens(s) for s in current_chunk)
                else:
                    current_chunk.append(sentence)
                    current_size += sentence_size
        
        # Add final chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks
    
    def chunk_text_paragraph_aware(self, text: str) -> List[str]:
        """
        Chunk text while preferring paragraph boundaries.
        """
        if not text:
            return []
        
        paragraphs = self.split_into_paragraphs(text)
        chunks = []
        current_chunk = []
        current_size = 0
        target_size = self.chunk_size
        
        for paragraph in paragraphs:
            paragraph_size = self.count_tokens(paragraph)
            
            # If paragraph is smaller than chunk size
            if paragraph_size <= target_size:
                if current_size + paragraph_size > target_size and current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = []
                    current_size = 0
                
                current_chunk.append(paragraph)
                current_size += paragraph_size
            else:
                # Large paragraph - chunk sentences within
                if current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = []
                    current_size = 0
                
                sub_chunks = self.chunk_text(paragraph)
                chunks.extend(sub_chunks)
        
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return [c for c in chunks if c.strip()]


# Global chunker instance
text_chunker = TextChunker()
