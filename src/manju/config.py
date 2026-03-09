from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://manju:manju_dev@localhost:5432/manju"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str = ""
    oss_access_key_id: str = ""
    oss_access_key_secret: str = ""
    oss_bucket_name: str = "manju-media"
    oss_endpoint: str = "https://oss-cn-hangzhou.aliyuncs.com"
    kling_api_key: str = ""
    kling_api_secret: str = ""
    seedance_api_key: str = ""
    runway_api_key: str = ""
    bilibili_access_token: str = ""
    douyin_access_token: str = ""
    kuaishou_access_token: str = ""
    # LLM
    llm_provider: str = "claude"  # claude / deepseek / openai_compatible
    deepseek_api_key: str = ""
    openai_compatible_api_key: str = ""
    openai_compatible_base_url: str = ""
    openai_compatible_model: str = ""
    # Video generation
    video_generator_primary: str = "kling"
    video_generator_fallback: str = ""
    video_generation_max_retries: int = 3
    enable_lip_sync: bool = True  # 启用口型同步
    # Crawling
    crawl_interval_minutes: int = 30
    # Logging
    log_level: str = "INFO"

    model_config = {"env_file": ".env"}


settings = Settings()

# 配置日志
import logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
