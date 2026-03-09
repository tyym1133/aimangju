import datetime as dt
import logging
import tempfile
import uuid

from sqlalchemy import select

from manju.core.orchestrator import transition_project
from manju.core.state_machine import ProjectStatus
from manju.db import async_session
from manju.models import FinalVideo, Project, PublishRecord, Script
from manju.publishers.bilibili import BilibiliPublisher
from manju.publishers.douyin import DouyinPublisher
from manju.publishers.kuaishou import KuaishouPublisher
from manju.publishers.xiaohongshu import XiaohongshuPublisher
from manju.publishers.base import BasePublisher, PublishContent

logger = logging.getLogger(__name__)

PUBLISHERS: dict[str, BasePublisher] = {
    "bilibili": BilibiliPublisher(),
    "douyin": DouyinPublisher(),
    "kuaishou": KuaishouPublisher(),
    "xiaohongshu": XiaohongshuPublisher(),
}


async def _generate_platform_content(
    script: Script, final: FinalVideo, platform: str
) -> PublishContent:
    """为指定平台生成定制化的发布内容（标题改写+封面截取）。"""
    title = script.title
    description = f"AI漫剧 | {script.title}"
    tags = ["漫剧", "AI", "短视频"]
    cover_path = None

    # LLM改写标题描述
    try:
        from manju.config import settings
        if settings.anthropic_api_key and not settings.anthropic_api_key.startswith("your"):
            from manju.generators.llm_client import LLMFactory
            from manju.generators.prompts import PLATFORM_REWRITE_SYSTEM, PLATFORM_REWRITE_USER

            synopsis = ""
            if script.frames:
                dialogues = [f.get("dialogue", "") for f in script.frames if f.get("dialogue")]
                synopsis = "；".join(dialogues[:3])

            llm = LLMFactory.get()
            result = await llm.generate_json(
                PLATFORM_REWRITE_SYSTEM,
                PLATFORM_REWRITE_USER.format(title=script.title, synopsis=synopsis),
            )
            if platform in result:
                plat_data = result[platform]
                title = plat_data.get("title", title)
                description = plat_data.get("description", description)
                tags = plat_data.get("tags", tags)
            logger.info(f"LLM改写{platform}标题: {title}")
    except Exception:
        logger.warning(f"LLM改写失败，使用默认标题", exc_info=True)

    # 封面截取
    try:
        from manju.utils.ffmpeg import extract_best_frame
        cover_path = tempfile.mktemp(suffix=".jpg")
        extract_best_frame(final.video_url, cover_path)
        logger.info(f"封面截取成功: {cover_path}")
    except Exception:
        logger.warning("封面截取失败，将不使用封面", exc_info=True)
        cover_path = None

    return PublishContent(
        title=title,
        description=description,
        video_path=final.video_url,
        tags=tags,
        cover_image_path=cover_path,
    )


async def run_publish(project_id: str):
    pid = uuid.UUID(project_id)
    async with async_session() as db:
        project = await db.get(Project, pid)
        if not project:
            return

        await transition_project(db, pid, ProjectStatus.PUBLISHING)

        try:
            final = (
                await db.execute(
                    select(FinalVideo).where(FinalVideo.project_id == pid).limit(1)
                )
            ).scalar_one()

            script = (
                await db.execute(
                    select(Script).where(Script.project_id == pid).order_by(Script.version.desc()).limit(1)
                )
            ).scalar_one()

            records = (
                await db.execute(
                    select(PublishRecord).where(
                        PublishRecord.project_id == pid, PublishRecord.status == "pending"
                    )
                )
            ).scalars().all()

            for record in records:
                publisher = PUBLISHERS.get(record.platform)
                if not publisher:
                    record.status = "failed"
                    continue

                content = await _generate_platform_content(script, final, record.platform)
                record.title = content.title

                result = await publisher.publish(content)
                if result.success:
                    record.status = "published"
                    record.platform_video_id = result.platform_video_id
                    record.publish_url = result.publish_url
                    record.published_at = dt.datetime.now()
                else:
                    record.status = "failed"

            await db.commit()
            await transition_project(db, pid, ProjectStatus.PUBLISHED)

        except Exception as e:
            logger.exception(f"Publishing failed for {pid}")
            await transition_project(db, pid, ProjectStatus.FAILED, str(e))
