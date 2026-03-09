FROM python:3.11-slim AS backend

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir .
COPY src/ src/
COPY alembic/ alembic/
COPY alembic.ini .

ENV PYTHONPATH=/app/src

FROM node:20-alpine AS frontend-build

WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM backend AS production

COPY --from=frontend-build /app/.next/standalone /app/frontend-standalone
COPY --from=frontend-build /app/.next/static /app/frontend-standalone/.next/static
COPY --from=frontend-build /app/public /app/frontend-standalone/public
