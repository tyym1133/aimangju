import logging

import httpx
from sqlalchemy import select

from manju.config import settings
from manju.db import async_session
from manju.models import PublishRecord

logger = logging.getLogger(__name__)


async def sync_bilibili_stats(record: PublishRecord) -> dict | None:
    """从B站API回收视频数据。"""
    if not record.platform_video_id:
        return None
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://api.bilibili.com/x/web-interface/view",
                params={"bvid": record.platform_video_id},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json().get("data", {}).get("stat", {})
            return {
                "views": data.get("view", 0),
                "likes": data.get("like", 0),
                "coins": data.get("coin", 0),
                "favorites": data.get("favorite", 0),
                "shares": data.get("share", 0),
                "comments": data.get("reply", 0),
                "danmaku": data.get("danmaku", 0),
            }
    except Exception:
        logger.warning(f"B站数据回收失败: {record.platform_video_id}", exc_info=True)
        return None


async def sync_all_stats():
    """回收所有已发布视频的数据。"""
    async with async_session() as db:
        records = (
            await db.execute(
                select(PublishRecord).where(PublishRecord.status == "published")
            )
        ).scalars().all()

        updated = 0
        for record in records:
            stats = None
            if record.platform == "bilibili":
                stats = await sync_bilibili_stats(record)

            if stats:
                record.stats = stats
                updated += 1

        await db.commit()
        logger.info(f"数据回收完成: {updated}/{len(records)} 条记录已更新")
