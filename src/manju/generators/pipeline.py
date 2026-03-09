import logging
import uuid

from sqlalchemy import select

from manju.core.orchestrator import advance_project, transition_project
from manju.core.state_machine import ProjectStatus
from manju.db import async_session
from manju.generators.llm_client import LLMFactory
from manju.generators.prompts import (
    OUTLINE_SYSTEM,
    OUTLINE_USER,
    STORYBOARD_SYSTEM,
    STORYBOARD_USER,
)
from manju.models import Hotspot, Project, Script
from manju.utils import project_log

logger = logging.getLogger(__name__)


async def run_script_generation(project_id: str):
    pid = uuid.UUID(project_id)
    async with async_session() as db:
        project = await db.get(Project, pid)
        if not project:
            return

        await transition_project(db, pid, ProjectStatus.SCRIPT_GENERATING)
        project_log.log(project_id, "开始生成脚本...")

        try:
            hotspot = await db.get(Hotspot, project.hotspot_id)

            llm = LLMFactory.get()
            project_log.log(project_id, f"使用 LLM: {llm.__class__.__name__}")

            # Stage 1: Generate outline + characters
            project_log.log(project_id, "阶段1: 生成故事大纲和角色设定...")
            outline = await llm.generate_json(
                OUTLINE_SYSTEM,
                OUTLINE_USER.format(topic=hotspot.title),
            )
            project_log.log(project_id, f"大纲生成完成: {outline.get('title', '?')}, {len(outline.get('characters', []))}个角色")

            # Stage 2: Generate storyboard frames
            project_log.log(project_id, "阶段2: 生成分镜脚本...")
            chars_desc = "\n".join(
                f"- {c['name']}({c['id']}): 外貌={c['appearance']}, 性格={c['personality']}"
                for c in outline["characters"]
            )
            storyboard = await llm.generate_json(
                STORYBOARD_SYSTEM,
                STORYBOARD_USER.format(
                    title=outline["title"],
                    synopsis=outline["synopsis"],
                    style=outline["style"],
                    characters_desc=chars_desc,
                ),
            )
            project_log.log(project_id, f"分镜生成完成: {len(storyboard.get('frames', []))}帧")

            # Save script
            script = Script(
                project_id=pid,
                version=1,
                title=outline["title"],
                characters=outline["characters"],
                frames=storyboard["frames"],
                style=outline.get("style"),
                bgm_mood=outline.get("bgm_mood"),
            )
            db.add(script)
            await transition_project(db, pid, ProjectStatus.SCRIPT_PENDING_REVIEW)
            project_log.log(project_id, "脚本已保存，等待审核")
            logger.info(f"Script generated for project {pid}: {outline['title']}")

        except Exception as e:
            logger.exception(f"Script generation failed for {pid}")
            project_log.log(project_id, f"脚本生成失败: {e}")
            await transition_project(db, pid, ProjectStatus.FAILED, str(e))
