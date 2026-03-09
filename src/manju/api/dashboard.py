from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from manju.db import get_db
from manju.models import ContentInsight, Hotspot, Project, PublishRecord
from manju.tasks import sync_stats

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """仪表盘统计数据。"""
    # 项目状态分布
    status_rows = (
        await db.execute(
            select(Project.status, func.count()).group_by(Project.status)
        )
    ).all()
    status_counts = {row[0]: row[1] for row in status_rows}

    # 热点总数
    hotspot_count = (await db.execute(select(func.count()).select_from(Hotspot))).scalar()

    # 发布数据汇总
    publish_rows = (
        await db.execute(
            select(PublishRecord.platform, func.count())
            .where(PublishRecord.status == "published")
            .group_by(PublishRecord.platform)
        )
    ).all()
    publish_counts = {row[0]: row[1] for row in publish_rows}

    return {
        "hotspot_count": hotspot_count,
        "project_status": status_counts,
        "publish_counts": publish_counts,
        "total_projects": sum(status_counts.values()),
        "total_published": sum(publish_counts.values()),
    }


@router.get("/performance")
async def get_performance_data(db: AsyncSession = Depends(get_db)):
    """各平台发布效果数据。"""
    records = (
        await db.execute(
            select(PublishRecord)
            .where(PublishRecord.status == "published", PublishRecord.stats.isnot(None))
            .order_by(PublishRecord.published_at.desc())
            .limit(50)
        )
    ).scalars().all()

    results = []
    totals = {"views": 0, "likes": 0, "comments": 0, "shares": 0}
    for r in records:
        stats = r.stats or {}
        entry = {
            "id": str(r.id),
            "project_id": str(r.project_id),
            "platform": r.platform,
            "title": r.title,
            "publish_url": r.publish_url,
            "published_at": r.published_at.isoformat() if r.published_at else None,
            "stats": stats,
        }
        results.append(entry)
        for key in totals:
            totals[key] += stats.get(key, 0)

    return {"records": results, "totals": totals}


@router.post("/sync-stats")
async def trigger_sync_stats():
    """手动触发数据回收。"""
    sync_stats.delay()
    return {"status": "sync_triggered"}


@router.post("/analyze")
async def trigger_analyze():
    """手动触发内容效果分析。"""
    from manju.tasks import analyze_effectiveness
    analyze_effectiveness.delay()
    return {"status": "analyze_triggered"}


@router.get("/insights")
async def get_insights(db: AsyncSession = Depends(get_db)):
    """获取内容效果洞察数据。"""
    rows = (
        await db.execute(
            select(ContentInsight).order_by(ContentInsight.effectiveness_score.desc())
        )
    ).scalars().all()
    result: dict[str, list] = {}
    for r in rows:
        result.setdefault(r.dimension, []).append({
            "value": r.dimension_value,
            "sample_count": r.sample_count,
            "avg_views": r.avg_views,
            "avg_likes": r.avg_likes,
            "avg_comments": r.avg_comments,
            "avg_shares": r.avg_shares,
            "effectiveness_score": r.effectiveness_score,
        })
    return result


@router.get("/recommendations")
async def get_recommendations():
    """获取基于效果数据的创作推荐。"""
    from manju.core.analytics import get_style_recommendations, get_source_effectiveness
    styles = await get_style_recommendations()
    sources = await get_source_effectiveness()
    return {"style_recommendations": styles, "source_effectiveness": sources}
