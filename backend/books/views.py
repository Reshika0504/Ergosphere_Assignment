"""
API Views for the Book Intelligence Platform.
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q

from .models import Book, BookChunk, ChatHistory
from .serializers import (
    BookListSerializer,
    BookDetailSerializer,
    BookUploadSerializer,
    AskQuestionSerializer,
    ChatHistorySerializer,
)
from .services import (
    ScraperService,
    RAGService,
    CacheService
)
from .services.chunker import text_chunker

logger = logging.getLogger(__name__)


class BookViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing books.
    
    Endpoints:
    - GET /api/books/ - List all books
    - GET /api/books/{id}/ - Get book details
    - POST /api/books/upload/ - Upload/scrape a new book
    - GET /api/books/{id}/recommendations/ - Get similar books
    - GET /api/books/{id}/chunks/ - Get book chunks
    """
    
    queryset = Book.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return BookListSerializer
        return BookDetailSerializer
    
    def list(self, request):
        """List all books with optional filtering."""
        queryset = self.get_queryset()
        
        # Apply filters
        search = request.query_params.get('search', None)
        genre = request.query_params.get('genre', None)
        min_rating = request.query_params.get('min_rating', None)
        
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(author__icontains=search) |
                Q(description__icontains=search)
            )
        
        if genre:
            queryset = queryset.filter(genre__icontains=genre)
        
        if min_rating:
            queryset = queryset.filter(rating__gte=float(min_rating))
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def retrieve(self, request, pk=None):
        """Get detailed book information."""
        try:
            book = self.get_object()
            serializer = BookDetailSerializer(book)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['get'])
    def recommendations(self, request, pk=None):
        """Get similar book recommendations."""
        try:
            rag_service = RAGService()
            recommendations = rag_service.recommend_similar(book_id=int(pk))
            
            return Response({
                'book_id': pk,
                'recommendations': recommendations
            })
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def chunks(self, request, pk=None):
        """Get all chunks for a book."""
        try:
            book = self.get_object()
            chunks = BookChunk.objects.filter(book=book).order_by('chunk_index')
            
            return Response({
                'book_id': pk,
                'total_chunks': chunks.count(),
                'chunks': [
                    {
                        'id': chunk.id,
                        'content': chunk.content,
                        'chunk_index': chunk.chunk_index,
                        'token_count': chunk.token_count
                    }
                    for chunk in chunks
                ]
            })
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def summarize(self, request, pk=None):
        """Generate summary for a book."""
        try:
            rag_service = RAGService()
            result = rag_service.summarize(book_id=int(pk))
            return Response(result)
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def classify_genre(self, request, pk=None):
        """Classify book genre using AI."""
        try:
            rag_service = RAGService()
            result = rag_service.classify_genre(book_id=int(pk))
            return Response(result)
        except Exception as e:
            logger.error(f"Error classifying genre: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def analyze_sentiment(self, request, pk=None):
        """Analyze sentiment for a book description."""
        try:
            rag_service = RAGService()
            result = rag_service.analyze_sentiment(book_id=int(pk))
            return Response(result)
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def upload(self, request):
        """
        Upload or scrape a new book.
        Either provide a URL to scrape or title/author for manual entry.
        """
        serializer = BookUploadSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        
        scraper = ScraperService()
        
        # Try scraping first
        if serializer.validated_data.get('url'):
            scraped_book = scraper.scrape_book(url=serializer.validated_data['url'])
        elif serializer.validated_data.get('title'):
            scraped_book = scraper.scrape_book(
                title=serializer.validated_data.get('title'),
                author=serializer.validated_data.get('author')
            )
        else:
            scraped_book = None
        
        # If scraping failed or no data provided, try sample books
        if scraped_book is None:
            sample_books = scraper.get_sample_books()
            if sample_books:
                scraped_book = sample_books[0]
        
        if scraped_book:
            # Create or update book
            book, created = Book.objects.update_or_create(
                title=scraped_book.title,
                author=scraped_book.author,
                defaults={
                    'description': scraped_book.description or serializer.validated_data.get('description', ''),
                    'rating': scraped_book.rating,
                    'reviews_count': scraped_book.reviews_count,
                    'url': scraped_book.url or serializer.validated_data.get('url', ''),
                    'genre': scraped_book.genre,
                    'cover_image_url': scraped_book.cover_image_url
                }
            )
            
            # Process book for RAG
            try:
                self._process_book_for_rag(book)
                self._generate_insights(book)
            except Exception as e:
                logger.error(f"Error processing book for RAG: {e}")
            
            return Response(
                BookDetailSerializer(book).data,
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
            )
        
        return Response(
            {'error': 'Could not retrieve book data'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    def _process_book_for_rag(self, book: Book):
        """Process book content into chunks and store embeddings."""
        from .services import EmbeddingService, VectorStoreService
        
        # Delete existing chunks
        BookChunk.objects.filter(book=book).delete()
        VectorStoreService().delete_book_chunks(book.id)
        
        # Get or create content for chunking
        content = book.description
        
        if not content or len(content) < 50:
            # Use sample content if no description
            content = f"{book.title} by {book.author}. {book.description or 'A compelling book worth reading.'}"
        
        # Chunk the content
        chunks = text_chunker.chunk_text(content)
        
        # Create chunk records
        chunk_records = []
        for i, chunk_text in enumerate(chunks):
            chunk = BookChunk.objects.create(
                book=book,
                content=chunk_text,
                chunk_index=i,
                token_count=text_chunker.count_tokens(chunk_text)
            )
            chunk_records.append({
                'id': chunk.id,
                'book_id': book.id,
                'content': chunk_text,
                'chunk_index': i
            })
        
        # Generate and store embeddings
        if chunk_records:
            embedding_service = EmbeddingService()
            embeddings = embedding_service.get_embeddings_batch(
                [c['content'] for c in chunk_records]
            )
            
            # Store in vector database
            vector_store = VectorStoreService()
            valid_chunk_records = []
            valid_embeddings = []
            for chunk_record, embedding in zip(chunk_records, embeddings):
                if embedding is not None:
                    valid_chunk_records.append(chunk_record)
                    valid_embeddings.append(embedding)
            if valid_chunk_records:
                vector_store.add_chunks(valid_chunk_records, valid_embeddings)

    def _generate_insights(self, book: Book):
        """Generate AI or heuristic insights after ingestion."""
        rag_service = RAGService()
        if not book.summary:
            rag_service.summarize(book.id)
        if not book.genre:
            rag_service.classify_genre(book.id)
        if not book.sentiment:
            rag_service.analyze_sentiment(book.id)
    
    @action(detail=False, methods=['post'])
    def load_samples(self, request):
        """Load sample books for testing."""
        scraper = ScraperService()
        sample_books = scraper.get_sample_books()
        
        created_books = []
        for scraped_book in sample_books:
            book, created = Book.objects.get_or_create(
                title=scraped_book.title,
                author=scraped_book.author,
                defaults={
                    'description': scraped_book.description,
                    'rating': scraped_book.rating,
                    'reviews_count': scraped_book.reviews_count,
                    'url': scraped_book.url,
                    'genre': scraped_book.genre,
                    'cover_image_url': scraped_book.cover_image_url
                }
            )
            
            if created:
                # Process for RAG
                try:
                    self._process_book_for_rag(book)
                    self._generate_insights(book)
                except Exception as e:
                    logger.error(f"Error processing book {book.title}: {e}")
            
            created_books.append({
                'id': book.id,
                'title': book.title,
                'created': created
            })
        
        return Response({
            'message': f'Loaded {len(created_books)} sample books',
            'books': created_books
        })


class AskQuestionView(APIView):
    """
    RAG-based Q&A endpoint.
    
    POST /api/ask/
    Body: { "question": "...", "session_id": "...", "book_id": ... }
    """
    
    def post(self, request):
        """Answer a question using RAG."""
        serializer = AskQuestionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )
        
        question = serializer.validated_data['question']
        session_id = serializer.validated_data.get('session_id', 'default')
        book_id = serializer.validated_data.get('book_id')
        
        try:
            rag_service = RAGService()
            result = rag_service.ask(
                question=question,
                book_id=book_id
            )
            
            # Save to chat history
            ChatHistory.objects.create(
                session_id=session_id,
                question=question,
                answer=result['answer'],
                sources=result['sources']
            )
            
            return Response(result)
        except Exception as e:
            logger.error(f"Error answering question: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ChatHistoryView(APIView):
    """
    View for managing chat history.
    
    GET /api/chat-history/?session_id=...
    """
    
    def get(self, request):
        """Get chat history for a session."""
        session_id = request.query_params.get('session_id', 'default')
        limit = int(request.query_params.get('limit', 20))
        
        history = ChatHistory.objects.filter(
            session_id=session_id
        ).order_by('-created_at')[:limit]
        
        serializer = ChatHistorySerializer(history, many=True)
        return Response(serializer.data)


class StatsView(APIView):
    """
    Get platform statistics.
    
    GET /api/stats/
    """
    
    def get(self, request):
        """Get platform statistics."""
        cache = CacheService()
        vector_store = VectorStoreService()
        
        return Response({
            'total_books': Book.objects.count(),
            'total_chunks': BookChunk.objects.count(),
            'total_conversations': ChatHistory.objects.count(),
            'cache_stats': cache.get_stats(),
            'vector_store_stats': vector_store.get_stats()
        })


@api_view(['GET'])
def health_check(request):
    """Health check endpoint."""
    return Response({
        'status': 'healthy',
        'message': 'Book Intelligence Platform API is running'
    })
