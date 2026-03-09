import logging
from pathlib import Path

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from manju.api import dashboard_router, hotspots_router, projects_router, publish_router, review_router, settings_router
from manju.config import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from manju.generators.llm_client import LLMFactory, OpenAICompatibleLLMClient

    # DeepSeek — 只需要 API Key
    if settings.deepseek_api_key:
        LLMFactory.register(
            OpenAICompatibleLLMClient(
                api_key=settings.deepseek_api_key,
                base_url="https://api.deepseek.com/v1",
                model="deepseek-chat",
                client_name="deepseek",
            )
        )
    # 自定义 OpenAI 兼容接口
    if settings.openai_compatible_api_key and settings.openai_compatible_base_url:
        LLMFactory.register(
            OpenAICompatibleLLMClient(
                api_key=settings.openai_compatible_api_key,
                base_url=settings.openai_compatible_base_url,
                model=settings.openai_compatible_model or "default",
            )
        )
    if settings.llm_provider:
        LLMFactory.set_default(settings.llm_provider)
    yield


app = FastAPI(title="Manju", description="AI漫剧自动化生产系统", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error: {request.method} {request.url.path}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(dashboard_router)
app.include_router(hotspots_router)
app.include_router(projects_router)
app.include_router(review_router)
app.include_router(publish_router)
app.include_router(settings_router)

# 静态文件服务 — 提供成品视频访问
MEDIA_DIR = Path(__file__).resolve().parents[2] / "media"
MEDIA_DIR.mkdir(exist_ok=True)
app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")


@app.get("/health")
async def health():
    checks = {"api": "ok"}
    # DB check
    try:
        from manju.db import async_session
        from sqlalchemy import text
        async with async_session() as db:
            await db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"
    # Redis check
    try:
        import redis
        r = redis.from_url(settings.redis_url, socket_timeout=2)
        r.ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "error"

    status = "ok" if all(v == "ok" for v in checks.values()) else "degraded"
    return {"status": status, "checks": checks}
