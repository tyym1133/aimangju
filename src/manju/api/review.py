import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from manju.core.orchestrator import advance_project, transition_project
from manju.core.state_machine import REVIEW_GATES, ProjectStatus
from manju.db import get_db
from manju.models import Project
from manju.schemas import ReviewAction

router = APIRouter(prefix="/review", tags=["review"])


@router.post("/{project_id}")
async def review_project(
    project_id: uuid.UUID, body: ReviewAction, db: AsyncSession = Depends(get_db)
):
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    current = ProjectStatus(project.status)
    if current not in REVIEW_GATES:
        raise HTTPException(400, f"Project not in review state (current: {current})")

    if body.action == "approve":
        # Move to the approved state
        if current == ProjectStatus.SCRIPT_PENDING_REVIEW:
            target = ProjectStatus.SCRIPT_APPROVED
        else:
            target = ProjectStatus.FINAL_APPROVED
        await transition_project(db, project_id, target)
        await advance_project(db, project_id)
        return {"status": "approved", "new_status": target.value}

    elif body.action == "reject":
        await transition_project(db, project_id, ProjectStatus.FAILED, error_message=body.comment)
        return {"status": "rejected"}

    raise HTTPException(400, "action must be 'approve' or 'reject'")
