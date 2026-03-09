import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from manju.core.state_machine import REVIEW_GATES, ProjectStatus, can_transition
from manju.models import Project

logger = logging.getLogger(__name__)


async def transition_project(
    db: AsyncSession, project_id, target_status: ProjectStatus, error_message: str | None = None
):
    """Transition a project to a new status, enforcing state machine rules."""
    project = await db.get(Project, project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found")

    current = ProjectStatus(project.status)
    if not can_transition(current, target_status):
        raise ValueError(f"Invalid transition: {current} -> {target_status}")

    project.status = target_status.value
    if error_message:
        project.error_message = error_message
    await db.commit()
    await db.refresh(project)
    logger.info(f"Project {project_id}: {current} -> {target_status}")
    return project


async def advance_project(db: AsyncSession, project_id):
    """Advance project to the next automatic step. Stops at review gates."""
    from manju.tasks import celery_app  # avoid circular

    project = await db.get(Project, project_id)
    if not project:
        return
    status = ProjectStatus(project.status)

    # Don't auto-advance past review gates
    if status in REVIEW_GATES:
        logger.info(f"Project {project_id} waiting at review gate: {status}")
        return

    task_map = {
        ProjectStatus.HOTSPOT_DETECTED: "manju.tasks.generate_script",
        ProjectStatus.SCRIPT_APPROVED: "manju.tasks.generate_video",
        ProjectStatus.VIDEO_SEGMENTS_READY: "manju.tasks.post_process",
        ProjectStatus.FINAL_APPROVED: "manju.tasks.publish_video",
    }

    task_name = task_map.get(status)
    if task_name:
        celery_app.send_task(task_name, args=[str(project_id)])
        logger.info(f"Project {project_id}: dispatched {task_name}")
