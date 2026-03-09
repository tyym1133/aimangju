import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from manju.core.orchestrator import advance_project
from manju.core.state_machine import ProjectStatus
from manju.db import get_db
from manju.models import FinalVideo, Hotspot, Project, PublishRecord, Script, VideoSegment
from manju.schemas import (
    ABTestCreate,
    BatchProjectCreate,
    FinalVideoOut,
    ProjectCreate,
    ProjectDetail,
    ProjectOut,
    PublishRecordOut,
    ScriptOut,
    VideoSegmentOut,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/", response_model=list[ProjectOut])
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).order_by(Project.updated_at.desc()).limit(50))
    return result.scalars().all()


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")

    # 聚合所有关联数据
    hotspot = await db.get(Hotspot, project.hotspot_id)
    scripts = (
        await db.execute(
            select(Script).where(Script.project_id == project_id).order_by(Script.version.desc())
        )
    ).scalars().all()
    segments = (
        await db.execute(
            select(VideoSegment).where(VideoSegment.project_id == project_id).order_by(VideoSegment.frame_index)
        )
    ).scalars().all()
    finals = (
        await db.execute(select(FinalVideo).where(FinalVideo.project_id == project_id))
    ).scalars().all()
    records = (
        await db.execute(select(PublishRecord).where(PublishRecord.project_id == project_id))
    ).scalars().all()

    return ProjectDetail(
        id=project.id,
        hotspot_id=project.hotspot_id,
        status=ProjectStatus(project.status),
        error_message=project.error_message,
        created_at=project.created_at,
        updated_at=project.updated_at,
        hotspot_title=hotspot.title if hotspot else None,
        scripts=[ScriptOut.model_validate(s) for s in scripts],
        video_segments=[VideoSegmentOut.model_validate(s) for s in segments],
        final_videos=[FinalVideoOut.model_validate(f) for f in finals],
        publish_records=[PublishRecordOut.model_validate(r) for r in records],
    )


@router.post("/", response_model=ProjectOut)
async def create_project(body: ProjectCreate, db: AsyncSession = Depends(get_db)):
    hotspot = await db.get(Hotspot, body.hotspot_id)
    if not hotspot:
        raise HTTPException(404, "Hotspot not found")
    project = Project(hotspot_id=body.hotspot_id, status=ProjectStatus.HOTSPOT_DETECTED.value,
                      video_config=body.video_config)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    await advance_project(db, project.id)
    return project


@router.post("/batch", response_model=list[ProjectOut])
async def batch_create_projects(body: BatchProjectCreate, db: AsyncSession = Depends(get_db)):
    """批量从热点池创建项目。"""
    projects = []
    for hid in body.hotspot_ids:
        hotspot = await db.get(Hotspot, hid)
        if not hotspot:
            continue
        p = Project(hotspot_id=hid, status=ProjectStatus.HOTSPOT_DETECTED.value)
        db.add(p)
        projects.append(p)
    await db.commit()
    for p in projects:
        await db.refresh(p)
        await advance_project(db, p.id)
    return projects


@router.post("/ab-test", response_model=list[ProjectOut])
async def create_ab_test(body: ABTestCreate, db: AsyncSession = Depends(get_db)):
    """A/B测试 — 同一热点生成多个变体项目，发布后对比效果。"""
    hotspot = await db.get(Hotspot, body.hotspot_id)
    if not hotspot:
        raise HTTPException(404, "Hotspot not found")
    group_id = f"ab_{body.hotspot_id}_{uuid.uuid4().hex[:8]}"
    projects = []
    for i in range(min(body.variant_count, 5)):
        p = Project(
            hotspot_id=body.hotspot_id,
            status=ProjectStatus.HOTSPOT_DETECTED.value,
            variant_group=group_id,
        )
        db.add(p)
        projects.append(p)
    await db.commit()
    for p in projects:
        await db.refresh(p)
        await advance_project(db, p.id)
    return projects


@router.get("/ab-test/{group_id}")
async def get_ab_test_results(group_id: str, db: AsyncSession = Depends(get_db)):
    """获取A/B测试分组的对比结果。"""
    projects = (
        await db.execute(
            select(Project).where(Project.variant_group == group_id)
        )
    ).scalars().all()
    if not projects:
        raise HTTPException(404, "AB test group not found")

    results = []
    for p in projects:
        records = (
            await db.execute(
                select(PublishRecord).where(
                    PublishRecord.project_id == p.id,
                    PublishRecord.status == "published",
                )
            )
        ).scalars().all()
        total_stats = {"views": 0, "likes": 0, "comments": 0, "shares": 0}
        for r in records:
            for k in total_stats:
                total_stats[k] += (r.stats or {}).get(k, 0)
        script = (
            await db.execute(
                select(Script).where(Script.project_id == p.id).order_by(Script.version.desc()).limit(1)
            )
        ).scalar_one_or_none()
        results.append({
            "project_id": str(p.id),
            "status": p.status,
            "title": script.title if script else None,
            "style": script.style if script else None,
            "publish_count": len(records),
            "stats": total_stats,
        })
    return {"group_id": group_id, "variants": results}


@router.put("/{project_id}/video-config")
async def update_video_config(project_id: uuid.UUID, config: dict, db: AsyncSession = Depends(get_db)):
    """更新项目的视频生成配置。"""
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    project.video_config = config
    await db.commit()
    return {"video_config": config}


@router.post("/{project_id}/advance")
async def manual_advance(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """手动推进项目到下一阶段。"""
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    status = ProjectStatus(project.status)
    # 不允许在生成中/处理中的状态手动推进
    blocked = {ProjectStatus.SCRIPT_GENERATING, ProjectStatus.VIDEO_GENERATING,
               ProjectStatus.POST_PROCESSING, ProjectStatus.PUBLISHING}
    if status in blocked:
        raise HTTPException(400, f"项目正在处理中（{status.value}），请等待完成")
    if status in (ProjectStatus.PUBLISHED, ProjectStatus.FAILED):
        raise HTTPException(400, f"项目已结束（{status.value}）")
    await advance_project(db, project.id)
    await db.refresh(project)
    return {"status": project.status}


# 失败状态回退映射：从哪个生成阶段失败，就回退到该阶段的前置状态
_RETRY_TARGETS = {
    "script_generating": ProjectStatus.HOTSPOT_DETECTED,
    "video_generating": ProjectStatus.SCRIPT_APPROVED,
    "post_processing": ProjectStatus.VIDEO_SEGMENTS_READY,
    "publishing": ProjectStatus.FINAL_APPROVED,
}


@router.post("/{project_id}/retry")
async def retry_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """重试失败的项目，回退到失败前的状态并重新触发。"""
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if project.status != ProjectStatus.FAILED.value:
        raise HTTPException(400, "只有失败状态的项目可以重试")

    # 从 error_message 或上下文推断回退目标，默认回退到最开始
    # 尝试根据已有数据判断失败在哪个阶段
    scripts = (await db.execute(
        select(Script).where(Script.project_id == project_id)
    )).scalars().all()
    segments = (await db.execute(
        select(VideoSegment).where(VideoSegment.project_id == project_id)
    )).scalars().all()
    finals = (await db.execute(
        select(FinalVideo).where(FinalVideo.project_id == project_id)
    )).scalars().all()

    if finals:
        target = ProjectStatus.FINAL_APPROVED
    elif segments:
        target = ProjectStatus.SCRIPT_APPROVED  # 重新生成视频
    elif scripts:
        target = ProjectStatus.SCRIPT_APPROVED  # 有脚本，从视频生成开始
    else:
        target = ProjectStatus.HOTSPOT_DETECTED  # 从头开始

    project.status = target.value
    project.error_message = None
    await db.commit()
    await db.refresh(project)
    await advance_project(db, project.id)
    return {"status": project.status}


@router.get("/{project_id}/logs")
async def get_project_logs(project_id: uuid.UUID, since: int = 0):
    """获取项目实时日志。"""
    from manju.utils import project_log
    logs = project_log.get_logs(str(project_id), since)
    return {"logs": logs, "next": since + len(logs)}


@router.get("/{project_id}/scripts", response_model=list[ScriptOut])
async def get_scripts(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Script).where(Script.project_id == project_id).order_by(Script.version.desc())
    )
    return result.scalars().all()


@router.get("/{project_id}/segments", response_model=list[VideoSegmentOut])
async def get_segments(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(VideoSegment)
        .where(VideoSegment.project_id == project_id)
        .order_by(VideoSegment.frame_index)
    )
    return result.scalars().all()


@router.get("/{project_id}/final", response_model=list[FinalVideoOut])
async def get_final_videos(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(FinalVideo).where(FinalVideo.project_id == project_id)
    )
    return result.scalars().all()
