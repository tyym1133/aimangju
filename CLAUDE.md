# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Manju — AI漫剧自动化生产系统 (AI Manga Drama Automated Production System)

Pipeline: Hotspot Crawling → Script Generation → Human Review → Video Generation → Post-processing → Human Review → Multi-platform Publishing

## Tech Stack

- Backend: Python 3.11+ / FastAPI / Celery + Redis / PostgreSQL / SQLAlchemy (async)
- Video generation: Abstract adapter layer (Kling, Seedance, Runway) with primary/fallback degradation
- LLM: Anthropic Claude API + OpenAI-compatible abstraction layer (supports DeepSeek, Qwen, etc.)
- TTS: edge-tts
- Video processing: FFmpeg
- DB migrations: Alembic
- Frontend: Next.js 15 + Tailwind CSS (10 pages)

## Commands

- `source .venv/bin/activate` — activate virtualenv
- `python -m pytest tests/ -v --ignore=tests/e2e_test.py` — run unit tests (23 tests)
- `python -m tests.e2e_test` — run end-to-end pipeline test (12 steps)
- `uvicorn manju.main:app --reload` — run API server (24 routes)
- `celery -A manju.tasks worker -l info` — run Celery worker
- `cd frontend && npm run dev` — run frontend dev server
- `alembic upgrade head` — run DB migrations

## Structure

- `src/manju/core/` — state machine (12 states) + orchestrator + analytics (feedback loop)
- `src/manju/models/` — SQLAlchemy ORM (7 tables including content_insights)
- `src/manju/api/` — FastAPI routes (dashboard, hotspots, projects, review, publish, settings)
- `src/manju/crawlers/` — hotspot crawlers (weibo, douyin, baidu, zhihu) with feedback-weighted scoring
- `src/manju/generators/` — LLM abstraction layer + script generation + platform title rewriting
- `src/manju/video/` — video generation abstract layer + adapters (kling, seedance, runway)
- `src/manju/postprocess/` — TTS, subtitles, FFmpeg composition
- `src/manju/publishers/` — multi-platform publishing (bilibili, douyin, kuaishou, xiaohongshu)
- `src/manju/utils/` — OSS storage, FFmpeg helpers
- `frontend/src/app/` — dashboard, hotspots, projects, review, publish, insights, settings

## Key Features

- Batch project creation from hotspot pool
- A/B testing: multiple script variants per hotspot with performance comparison
- Content effectiveness feedback loop: auto-adjusts hotspot scoring based on historical publish performance
- Platform-specific title rewriting via LLM
- Video generator primary/fallback degradation
- Character consistency via reference images
