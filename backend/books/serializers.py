"""
Serializers for the Book Intelligence Platform API.
"""
from rest_framework import serializers
from .models import Book, BookChunk, ChatHistory


class BookChunkSerializer(serializers.ModelSerializer):
    """Serializer for BookChunk model."""
    
    class Meta:
        model = BookChunk
        fields = ['id', 'content', 'chunk_index', 'token_count']


class BookListSerializer(serializers.ModelSerializer):
    """Serializer for listing books (minimal info)."""
    
    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'description', 
            'rating', 'reviews_count', 'genre', 'summary', 'sentiment', 'url', 'cover_image_url'
        ]


class BookDetailSerializer(serializers.ModelSerializer):
    """Serializer for detailed book information."""
    
    chunks = BookChunkSerializer(many=True, read_only=True)
    
    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'description', 'rating', 
            'reviews_count', 'url', 'genre', 'summary', 'sentiment',
            'cover_image_url', 'chunks', 'created_at', 'updated_at'
        ]


class BookUploadSerializer(serializers.Serializer):
    """Serializer for book upload request."""
    
    url = serializers.URLField(required=False, allow_blank=True)
    title = serializers.CharField(required=False, allow_blank=True)
    author = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    
    def validate(self, data):
        # Either URL or title/author must be provided
        if not data.get('url') and not (data.get('title') or data.get('author')):
            raise serializers.ValidationError(
                "Either 'url' or 'title'/'author' must be provided."
            )
        return data


class AskQuestionSerializer(serializers.Serializer):
    """Serializer for ask question request."""
    
    question = serializers.CharField()
    session_id = serializers.CharField(required=False, default='default')
    book_id = serializers.IntegerField(required=False, allow_null=True)


class ChatHistorySerializer(serializers.ModelSerializer):
    """Serializer for chat history."""
    
    class Meta:
        model = ChatHistory
        fields = ['id', 'session_id', 'question', 'answer', 'sources', 'created_at']


class RecommendationSerializer(serializers.ModelSerializer):
    """Serializer for book recommendations."""
    
    similarity_score = serializers.FloatField(required=False)
    
    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'description', 
            'rating', 'genre', 'cover_image_url', 'similarity_score'
        ]
