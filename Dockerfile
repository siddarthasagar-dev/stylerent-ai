# Stage 1: Build React + Vite frontend
FROM node:20-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI backend + serve compiled frontend/dist
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Pre-generate studio garment PNGs and compile bytecode during image build for fast cold starts
RUN python -m compileall -q backend/app && \
    python -c "from app.seed import SEED_PRODUCTS; from app.image_gen import generate_garment_image; [generate_garment_image(f\"{p['slug']}.png\", p['sub_category'], p['color_hex'], p['attributes'].get('pattern', 'plain')) for p in SEED_PRODUCTS]"

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
