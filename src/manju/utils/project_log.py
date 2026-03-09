import time

import redis

from manju.config import settings

_redis = redis.from_url(settings.redis_url, decode_responses=True)


def _key(project_id: str) -> str:
    return f"manju:logs:{project_id}"


def log(project_id: str, message: str):
    """追加一条项目日志到 Redis（保留最近 200 条，TTL 24h）。"""
    k = _key(project_id)
    entry = f"[{time.strftime('%H:%M:%S')}] {message}"
    _redis.rpush(k, entry)
    _redis.ltrim(k, -200, -1)
    _redis.expire(k, 86400)


def get_logs(project_id: str, since: int = 0) -> list[str]:
    """获取项目日志，since 为起始索引。"""
    return _redis.lrange(_key(project_id), since, -1)
