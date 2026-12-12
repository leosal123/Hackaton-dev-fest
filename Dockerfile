# Imagen para Google Cloud Run. Contexto de build = esta carpeta (gemmype-demo).
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY backend/app backend/app
COPY frontend frontend
RUN useradd --no-create-home app && chown -R app /app
USER app
WORKDIR /app/backend
# Cloud Run inyecta $PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
