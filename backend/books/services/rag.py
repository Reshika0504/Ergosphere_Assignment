"""
RAG (Retrieval-Augmented Generation) service for answering questions about books.
Integrates with LM Studio or OpenAI for LLM inference and includes deterministic
fallbacks so the platform remains functional offline.
"""
import logging
import re
from collections import Counter
from typing import Dict, List, Optional

from django.conf import settings

from .embedding import embedding_service
from .vector_store import vector_store_service

logger = logging.getLogger(__name__)


GENRE_KEYWORDS = {
    "Fantasy": ["magic", "wizard", "dragon", "kingdom", "ring", "middle-earth", "sorcerer"],
    "Science Fiction": ["space", "galaxy", "robot", "future", "alien", "technology", "science fiction"],
    "Dystopian": ["totalitarian", "surveillance", "state", "big brother", "rebellion", "dystopian"],
    "Romance": ["love", "marriage", "romantic", "relationship", "courtship"],
    "Mystery": ["murder", "mystery", "detective", "investigation", "crime"],
    "Thriller": ["conspiracy", "thriller", "suspense", "danger", "chase"],
    "Coming of Age": ["teenage", "growing up", "adolescence", "loss of innocence"],
    "Magical Realism": ["multi-generational", "myth", "magical realism", "surreal"],
    "Literary Fiction": ["social upheaval", "idealism", "decadence", "society", "literary"],
    "History": ["historical", "war", "century", "empire", "history"],
}

POSITIVE_WORDS = {
    "warmth", "humor", "compelling", "beautiful", "epic", "renowned", "hope", "love", "wonder", "insightful"
}
NEGATIVE_WORDS = {
    "hate", "loss", "inequality", "expelled", "troubled", "rape", "destruction", "alienation", "dark", "fear"
}


class RAGService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._llm_client = None
        self._use_lm_studio = True
        self._load_llm_client()
        self._initialized = True

    def _load_llm_client(self):
        lm_studio_url = settings.LM_STUDIO_URL
        if lm_studio_url:
            try:
                import openai

                self._llm_client = openai.OpenAI(
                    base_url=lm_studio_url,
                    api_key="not-needed",
                )
                self._use_lm_studio = True
            except Exception as exc:
                logger.warning(f"LM Studio not available: {exc}")
                self._use_lm_studio = False

        if self._llm_client is None and settings.OPENAI_API_KEY:
            try:
                import openai

                self._llm_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                self._use_lm_studio = False
            except Exception as exc:
                logger.error(f"OpenAI client init failed: {exc}")

    def _build_context(self, chunks: List[Dict], book_titles: Dict[int, str]) -> str:
        context_parts = []
        for index, chunk in enumerate(chunks, start=1):
            fallback_title = f"Book {chunk['book_id']}"
            title = book_titles.get(chunk["book_id"], fallback_title)
            context_parts.append(f"[Source {index}: {title}]\n{chunk['content']}")
        return "\n\n".join(context_parts)

    def _build_prompt(self, question: str, context: str) -> str:
        return f"""Answer the question using only the context below.
Use short, direct sentences.
Always cite supporting book titles inline.
If the context is insufficient, say that clearly.

Context:
{context}

Question: {question}

Answer:"""

    def _call_llm(self, prompt: str) -> Optional[str]:
        if self._llm_client is None:
            return None

        try:
            model = "local-model" if self._use_lm_studio else "gpt-4o-mini"
            response = self._llm_client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You answer questions about books and always attribute claims to the provided sources.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=600,
                temperature=0.4,
            )
            return response.choices[0].message.content
        except Exception as exc:
            logger.warning(f"LLM call failed, using fallback: {exc}")
            return None

    def _sentences(self, text: str) -> List[str]:
        return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", text or "") if sentence.strip()]

    def _fallback_summary(self, book) -> str:
        sentences = self._sentences(book.description)
        if not sentences:
            return f"{book.title} by {book.author} is part of the catalog with limited descriptive metadata."
        top_sentences = sentences[:2]
        return " ".join(top_sentences)

    def _fallback_genre(self, text: str) -> str:
        lowered = text.lower()
        for genre, keywords in GENRE_KEYWORDS.items():
            if any(keyword in lowered for keyword in keywords):
                return genre
        return "Fiction"

    def _fallback_sentiment(self, text: str) -> Dict:
        words = re.findall(r"[a-zA-Z']+", text.lower())
        counts = Counter(words)
        positive_score = sum(counts[word] for word in POSITIVE_WORDS)
        negative_score = sum(counts[word] for word in NEGATIVE_WORDS)
        if positive_score > negative_score:
            label = "Positive"
        elif negative_score > positive_score:
            label = "Negative"
        else:
            label = "Mixed"
        confidence = min(0.95, 0.55 + abs(positive_score - negative_score) * 0.08)
        return {"sentiment": label, "confidence": round(confidence, 2)}

    def _fallback_answer(self, question: str, chunks: List[Dict], book_titles: Dict[int, str]) -> str:
        intro = "Based on the retrieved passages"
        question_terms = {term for term in re.findall(r"[a-zA-Z']+", question.lower()) if len(term) > 3}
        ranked_sentences = []

        for chunk in chunks:
            title = book_titles.get(chunk["book_id"], f"Book {chunk['book_id']}")
            for sentence in self._sentences(chunk["content"]):
                sentence_terms = set(re.findall(r"[a-zA-Z']+", sentence.lower()))
                overlap = len(question_terms & sentence_terms)
                ranked_sentences.append((overlap, chunk["similarity"], title, sentence))

        ranked_sentences.sort(key=lambda item: (item[0], item[1]), reverse=True)
        best = [item for item in ranked_sentences if item[3]][:3]
        if not best:
            return "I couldn't assemble a reliable answer from the retrieved book passages."

        joined = " ".join(f"{sentence} ({title})" for _, _, title, sentence in best)
        return f"{intro}: {joined}"

    def ask(self, question: str, book_id: Optional[int] = None, top_k: int = 5) -> Dict:
        question_embedding = embedding_service.get_embedding(question)
        if question_embedding is None:
            return {
                "answer": "Failed to generate an embedding for the question.",
                "sources": [],
                "chunks": [],
            }

        chunks = vector_store_service.search(
            query_embedding=question_embedding,
            top_k=top_k,
            book_id=book_id,
        )
        if not chunks:
            return {
                "answer": "I couldn't find relevant passages in the indexed books.",
                "sources": [],
                "chunks": [],
            }

        from books.models import Book

        books = Book.objects.filter(id__in=sorted({chunk["book_id"] for chunk in chunks}))
        book_titles = {book.id: book.title for book in books}
        context = self._build_context(chunks, book_titles)
        answer = self._call_llm(self._build_prompt(question, context))
        if not answer:
            answer = self._fallback_answer(question, chunks, book_titles)

        sources = []
        for chunk in chunks:
            title = book_titles.get(chunk["book_id"])
            if title and title not in sources:
                sources.append(title)

        return {
            "answer": answer,
            "sources": sources,
            "chunks": [
                {
                    "content": chunk["content"],
                    "book_title": book_titles.get(chunk["book_id"]),
                    "similarity": round(chunk["similarity"], 4),
                }
                for chunk in chunks
            ],
        }

    def summarize(self, book_id: int) -> Dict:
        from books.models import Book, BookChunk

        try:
            book = Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return {"summary": "Book not found.", "sources": []}

        chunks = BookChunk.objects.filter(book_id=book_id).order_by("chunk_index")
        if not chunks.exists():
            summary = self._fallback_summary(book)
        else:
            content = "\n\n".join(chunk.content for chunk in chunks[:6])
            prompt = f"""Summarize "{book.title}" by {book.author} in 2-3 sentences.
Focus on premise, themes, and tone.

Content:
{content}

Summary:"""
            summary = self._call_llm(prompt) or self._fallback_summary(book)

        book.summary = summary.strip()
        book.save(update_fields=["summary", "updated_at"])
        return {"summary": book.summary, "sources": [book.title]}

    def classify_genre(self, book_id: int) -> Dict:
        from books.models import Book

        try:
            book = Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return {"genre": "Unknown", "confidence": 0.0, "sources": []}

        prompt = f"""Classify the genre of this book using one genre label only.
Book: {book.title}
Author: {book.author}
Description: {book.description or 'No description available'}

Genre:"""
        response = self._call_llm(prompt)
        genre = (response or "").strip().splitlines()[0]
        genre = re.sub(r"[^a-zA-Z\s-]", "", genre).strip() or self._fallback_genre(book.description or "")

        book.genre = genre
        book.save(update_fields=["genre", "updated_at"])
        return {"genre": genre, "confidence": 0.8 if response else 0.65, "sources": [book.title]}

    def analyze_sentiment(self, book_id: int) -> Dict:
        from books.models import Book

        try:
            book = Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return {"sentiment": "Unknown", "confidence": 0.0, "sources": []}

        prompt = f"""Read the description and classify its overall tone as Positive, Negative, or Mixed.
Respond in the format: LABEL

Description:
{book.description or 'No description available'}"""
        response = self._call_llm(prompt)
        if response:
            sentiment = response.strip().splitlines()[0].title()
            confidence = 0.78
        else:
            fallback = self._fallback_sentiment(book.description or "")
            sentiment = fallback["sentiment"]
            confidence = fallback["confidence"]

        book.sentiment = sentiment
        book.save(update_fields=["sentiment", "updated_at"])
        return {"sentiment": sentiment, "confidence": confidence, "sources": [book.title]}

    def recommend_similar(self, book_id: int, top_k: int = 5) -> List[Dict]:
        from books.models import Book, BookChunk
        import numpy as np

        try:
            Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return []

        chunks = BookChunk.objects.filter(book_id=book_id).order_by("chunk_index")
        if not chunks.exists():
            return []

        embeddings = []
        for chunk in chunks:
            embedding = embedding_service.get_embedding(chunk.content)
            if embedding is not None:
                embeddings.append(embedding)

        if not embeddings:
            return []

        avg_embedding = np.mean(embeddings, axis=0).tolist()
        similar_chunks = vector_store_service.search(query_embedding=avg_embedding, top_k=top_k * 3)

        recommendations = []
        seen_books = {book_id}
        for chunk in similar_chunks:
            other_book_id = chunk["book_id"]
            if other_book_id in seen_books:
                continue
            seen_books.add(other_book_id)
            try:
                other = Book.objects.get(id=other_book_id)
            except Book.DoesNotExist:
                continue

            recommendations.append(
                {
                    "id": other.id,
                    "title": other.title,
                    "author": other.author,
                    "description": other.description,
                    "rating": float(other.rating) if other.rating is not None else None,
                    "genre": other.genre,
                    "summary": other.summary,
                    "similarity": round(chunk["similarity"], 4),
                }
            )
            if len(recommendations) >= top_k:
                break

        return recommendations


rag_service = RAGService()
