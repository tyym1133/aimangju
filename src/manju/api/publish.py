import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from manju.core.state_machine import ProjectStatus
from manju.db import get_db
from manju.models import Project, PublishRecord
from manju.schemas import PublishRecordOut, PublishRequest
from manju.tasks import publish_video

router = APIRouter(prefix="/publish", tags=["publish"])


@router.post("/{project_id}", response_model=PublishRecordOut)
async def publish_project(
    project_id: uuid.UUID, body: PublishRequest, db: AsyncSession = Depends(get_db)
):
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if project.status != ProjectStatus.FINAL_APPROVED.value:
        raise HTTPException(400, "Project must be in FINAL_APPROVED status to publish")

    record = PublishRecord(project_id=project_id, platform=body.platform, status="pending")
    db.add(record)
    await db.commit()
    await db.refresh(record)
    publish_video.delay(str(project_id))
    return record


@router.get("/{project_id}/records", response_model=list[PublishRecordOut])
async def list_publish_records(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PublishRecord).where(PublishRecord.project_id == project_id)
    )
    return result.scalars().all()
