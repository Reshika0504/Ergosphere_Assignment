FROM node:20-bookworm-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim AS backend-runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/backend/requirements.txt

COPY backend/ /app/backend/
COPY --from=frontend-builder /app/frontend/dist /app/backend/frontend_dist
COPY docker/entrypoint.sh /app/docker/entrypoint.sh

RUN mkdir -p /app/data/vector_store /app/data/hf-cache \
    && chmod +x /app/docker/entrypoint.sh

ENV DEBUG=False \
    PORT=10000 \
    USE_SQLITE=False \
    ENABLE_TRANSFORMER_EMBEDDINGS=False \
    HF_CACHE_DIR=/app/data/hf-cache \
    VECTOR_STORE_PATH=/app/data/vector_store \
    PYTHONPATH=/app/backend

EXPOSE 10000

CMD ["/app/docker/entrypoint.sh"]
