FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.13.18-slim-trixie AS base
COPY --from=uv /uv /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    PATH=/app/.venv/bin:$PATH \
    FASTEMBED_CACHE_PATH=/models
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./

FROM base AS packages
RUN uv sync --frozen --no-dev

FROM packages AS model
COPY backend/app ./app
RUN python -m app.clients.embeddings.local

FROM packages AS dev
RUN uv sync --frozen
COPY --from=model /models /models
COPY backend/ ./
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--timeout-graceful-shutdown", "5"]

FROM packages AS build
COPY backend/ ./

FROM python:3.13.18-slim-trixie AS runtime
ENV PYTHONUNBUFFERED=1 \
    PATH=/app/.venv/bin:$PATH \
    FASTEMBED_CACHE_PATH=/models
RUN groupadd --system --gid 1001 app && useradd --system --uid 1001 --gid app --no-create-home app
WORKDIR /app
COPY --from=build --chown=app:app /app /app
COPY --from=model --chown=app:app /models /models
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--timeout-graceful-shutdown", "5"]
