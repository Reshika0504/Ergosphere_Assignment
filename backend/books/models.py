"""
Database models for the Book Intelligence Platform.
"""
from django.db import models


class Book(models.Model):
    """Model representing a book in the platform."""
    
    title = models.CharField(max_length=500)
    author = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    reviews_count = models.IntegerField(default=0)
    url = models.URLField(max_length=1000, blank=True)
    genre = models.CharField(max_length=100, blank=True)
    summary = models.TextField(blank=True)
    sentiment = models.CharField(max_length=50, blank=True)
    cover_image_url = models.URLField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'books'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['author']),
            models.Index(fields=['rating']),
        ]

    def __str__(self):
        return f"{self.title} by {self.author}"


class BookChunk(models.Model):
    """Model representing a chunk of book content for RAG processing."""
    
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='chunks')
    content = models.TextField()
    chunk_index = models.IntegerField()
    embedding_id = models.CharField(max_length=100, blank=True)
    token_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'book_chunks'
        ordering = ['book', 'chunk_index']
        indexes = [
            models.Index(fields=['book', 'chunk_index']),
        ]

    def __str__(self):
        return f"Chunk {self.chunk_index} of {self.book.title}"


class ChatHistory(models.Model):
    """Model for storing chat history between user and AI."""
    
    session_id = models.CharField(max_length=100, default='default')
    question = models.TextField()
    answer = models.TextField()
    sources = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chat_history'
        ordering = ['-created_at']

    def __str__(self):
        return f"Q: {self.question[:50]}..."
