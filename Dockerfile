FROM ghcr.io/astral-sh/uv:0.13.14 AS uv

FROM python:3.12-slim AS builder

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app/backend

COPY backend/pyproject.toml backend/uv.lock ./

RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/backend/.venv/bin:$PATH" \
    PORT=8080

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 \
       --gid app \
       --no-create-home \
       --shell /usr/sbin/nologin app

WORKDIR /app/backend

COPY --from=builder /app/backend/.venv .venv
COPY backend/app ./app

RUN mkdir -p /app/backend/data \
    && chown app:app /app/backend/data

USER app

EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
