# Book Intelligence Platform

Full-stack web application for scraping book data, storing metadata in Django, generating AI insights, and answering user questions through a RAG pipeline with citations.

## Features

- Selenium/Open Library scraping workflow with sample-data fallback
- Django REST Framework APIs for listing, detail retrieval, ingestion, recommendations, stats, and RAG Q&A
- MySQL-ready metadata schema with SQLite fallback for local setup
- FAISS/Chroma-compatible vector layer with smart chunking and cached embeddings
- AI insights: summary, genre classification, sentiment analysis, and related-book recommendations
- React + Tailwind frontend with dashboard, book detail page, and Q&A interface
- Offline-safe fallbacks for embeddings and answers when OpenAI/LM Studio is unavailable

## Tech Stack

- Backend: Django, Django REST Framework, Selenium, FAISS, sentence-transformers
- Database: MySQL or SQLite for development
- Vector Search: FAISS by default, ChromaDB supported
- Frontend: React, Vite, Tailwind CSS
- LLM: LM Studio or OpenAI API, with deterministic fallback behavior

## Repository Structure

```text
backend/
  book_platform/
  books/
  manage.py
  requirements.txt
frontend/
  src/
  package.json
README.md
```

## Render Deployment

This repo is now set up for a single-service Render deploy:

- Render builds the React frontend inside the Docker image.
- Django serves the compiled frontend and `/api/*` from the same domain.
- Render Postgres is provisioned through `render.yaml`.
- A persistent disk stores the FAISS vector index and Hugging Face cache between deploys.

### Deploy Steps

1. Push this repository to GitHub.
2. In Render, create a new Blueprint and point it at this repo.
3. Render will detect `render.yaml` and provision:
   - `book-intelligence-platform` web service
   - `book-intelligence-platform-db` Postgres database
4. Set `OPENAI_API_KEY` during blueprint creation only if you want OpenAI-backed answers. The app still works without it.
5. After the initial deploy, open `https://book-intelligence-platform.onrender.com`.

### Render Notes

- The backend runs migrations and `collectstatic` on startup.
- The frontend uses same-origin `/api`, so no separate frontend service is required.
- `ENABLE_TRANSFORMER_EMBEDDINGS` is disabled in the container by default to keep deploys lighter and avoid model-download failures. The platform still works with deterministic fallback embeddings.
- If your Render-generated public hostname differs from `book-intelligence-platform.onrender.com`, update `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `CORS_ORIGINS` in the Render dashboard after the first deploy.

## UI Previews

The assets below are lightweight preview placeholders. Replace them with real runtime screenshots before final submission.

![Dashboard Preview](docs/screenshots/dashboard.svg)
![Catalog Preview](docs/screenshots/catalog.svg)
![Book Detail Preview](docs/screenshots/book-detail.svg)
![Q&A Preview](docs/screenshots/qa.svg)

## Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

Notes:

- Set `USE_SQLITE=True` in `.env` for the fastest local setup.
- To use MySQL, switch `USE_SQLITE=False` and set the `DB_*` variables.
- For higher-quality generations, run LM Studio locally or set `OPENAI_API_KEY`.

## Frontend Setup

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend runs on `http://localhost:3000` by default and expects the backend at `http://127.0.0.1:8000/api`.

## API Documentation

### Health

- `GET /api/health/`

### Books

- `GET /api/books/`
  - Query params: `search`, `genre`, `min_rating`
- `GET /api/books/{id}/`
- `GET /api/books/{id}/recommendations/`
- `GET /api/books/{id}/chunks/`
- `POST /api/books/upload/`
- `POST /api/books/load_samples/`
- `POST /api/books/{id}/summarize/`
- `POST /api/books/{id}/classify_genre/`
- `POST /api/books/{id}/analyze_sentiment/`

### RAG and Conversation

- `POST /api/ask/`
- `GET /api/chat-history/?session_id=demo-session`
- `GET /api/stats/`

## Example Requests

### Load sample books

```bash
curl -X POST http://127.0.0.1:8000/api/books/load_samples/
```

### Upload a book

```bash
curl -X POST http://127.0.0.1:8000/api/books/upload/ \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Dune\",\"author\":\"Frank Herbert\",\"description\":\"An epic science fiction novel about politics, prophecy, ecology, and power on the desert planet Arrakis.\"}"
```

### Ask a RAG question

```bash
curl -X POST http://127.0.0.1:8000/api/ask/ \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"Which books in the database explore authoritarian control?\",\"session_id\":\"demo-session\"}"
```

## Sample Questions and Expected System Behavior

- `Which books are dystopian and why?`
  - Returns a cited answer grounded in retrieved chunks from books such as `1984` and `Brave New World`.
- `Summarize the tone of The Great Gatsby.`
  - Uses the book-specific chunk set and returns an answer with source references.
- `If I liked Harry Potter and the Sorcerer's Stone, what else should I read?`
  - Uses embedding similarity and returns related books with similarity scores.
- `What themes appear across these books?`
  - Searches the indexed chunk corpus and answers from the most relevant passages.

## RAG Pipeline Notes

1. Book metadata is scraped or manually submitted.
2. Descriptions are chunked with overlap-aware sentence splitting.
3. Embeddings are cached to avoid recomputation.
4. Chunks are stored in FAISS or Chroma for similarity search.
5. User questions are embedded and matched against chunk vectors.
6. Retrieved context is sent to LM Studio/OpenAI when available.
7. If no LLM is configured, the backend returns an extractive fallback answer with citations.

## Verification

- Backend Python syntax check completed with `py_compile` across all backend `.py` files.
- Render deployment assets added: `Dockerfile`, `docker/entrypoint.sh`, `frontend/vite.config.js`, and `render.yaml`.

## Submission Notes

- Add real screenshots to `docs/screenshots/` after running the UI locally.
- Initialize a Git repository and push to GitHub before submitting the form.
