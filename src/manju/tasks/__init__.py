import logging

from celery import Celery
from celery.schedules import crontab

from manju.config import settings

celery_app = Celery("manju", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery_app.conf.beat_schedule = {
    "crawl-hotspots": {
        "task": "manju.tasks.crawl_hotspots",
        "schedule": crontab(minute=f"*/{settings.crawl_interval_minutes}"),
    },
    "sync-stats": {
        "task": "manju.tasks.sync_stats",
        "schedule": crontab(hour="*/6"),  # 每6小时回收一次数据
    },
    "analyze-effectiveness": {
        "task": "manju.tasks.analyze_effectiveness",
        "schedule": crontab(hour="3", minute="0"),  # 每天凌晨3点分析
    },
}

logger = logging.getLogger(__name__)


def _reload_settings():
    """从.env重新加载配置并重新初始化LLM。"""
    from pydantic_settings import BaseSettings
    from manju.generators.llm_client import ClaudeLLMClient, LLMFactory, OpenAICompatibleLLMClient
    import manju.config as config_module

    # 重新从.env读取
    fresh = config_module.Settings()
    # 更新全局settings对象的所有字段
    for field in fresh.model_fields:
        setattr(config_module.settings, field, getattr(fresh, field))

    # 重新注册LLM
    LLMFactory.register(ClaudeLLMClient())
    if config_module.settings.deepseek_api_key:
        LLMFactory.register(OpenAICompatibleLLMClient(
            api_key=config_module.settings.deepseek_api_key,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            client_name="deepseek",
        ))
    if config_module.settings.openai_compatible_api_key and config_module.settings.openai_compatible_base_url:
        LLMFactory.register(OpenAICompatibleLLMClient(
            api_key=config_module.settings.openai_compatible_api_key,
            base_url=config_module.settings.openai_compatible_base_url,
            model=config_module.settings.openai_compatible_model or "default",
        ))
    if config_module.settings.llm_provider:
        LLMFactory.set_default(config_module.settings.llm_provider)


def _run_async(coro):
    """在Celery同步worker中运行异步协程。每次创建新的event loop和engine避免连接冲突。"""
    import asyncio

    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    import manju.db as db_module

    _reload_settings()

    loop = asyncio.new_event_loop()
    # dispose 掉 fork 继承的旧 engine（连接池在 fork 后不可用）
    try:
        loop.run_until_complete(db_module.engine.dispose())
    except Exception:
        pass
    # 创建全新的 engine 和 session
    task_engine = create_async_engine(db_module.engine.url, pool_size=2, max_overflow=0)
    task_session = async_sessionmaker(task_engine, expire_on_commit=False)
    original_engine = db_module.engine
    original_session = db_module.async_session
    db_module.engine = task_engine
    db_module.async_session = task_session
    try:
        return loop.run_until_complete(coro)
    finally:
        db_module.engine = original_engine
        db_module.async_session = original_session
        loop.run_until_complete(task_engine.dispose())
        loop.close()


@celery_app.task(name="manju.tasks.crawl_hotspots")
def crawl_hotspots():
    from manju.crawlers.runner import run_all_crawlers
    _run_async(run_all_crawlers())


@celery_app.task(name="manju.tasks.generate_script", bind=True, max_retries=2,
                 autoretry_for=(Exception,), retry_backoff=30)
def generate_script(self, project_id: str):
    from manju.generators.pipeline import run_script_generation
    _run_async(run_script_generation(project_id))


@celery_app.task(name="manju.tasks.generate_video", bind=True, max_retries=1,
                 autoretry_for=(Exception,), retry_backoff=60)
def generate_video(self, project_id: str):
    from manju.video.orchestrator import run_video_generation
    _run_async(run_video_generation(project_id))


@celery_app.task(name="manju.tasks.post_process", bind=True, max_retries=1,
                 autoretry_for=(Exception,), retry_backoff=30)
def post_process(self, project_id: str):
    from manju.postprocess.pipeline import run_post_processing
    _run_async(run_post_processing(project_id))


@celery_app.task(name="manju.tasks.publish_video", bind=True, max_retries=2,
                 autoretry_for=(Exception,), retry_backoff=30)
def publish_video(self, project_id: str):
    from manju.publishers.runner import run_publish
    _run_async(run_publish(project_id))


@celery_app.task(name="manju.tasks.sync_stats")
def sync_stats():
    from manju.publishers.stats import sync_all_stats
    _run_async(sync_all_stats())


@celery_app.task(name="manju.tasks.analyze_effectiveness")
def analyze_effectiveness():
    from manju.core.analytics import analyze_content_effectiveness
    _run_async(analyze_content_effectiveness())
