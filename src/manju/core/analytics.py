"""内容效果分析 — 反馈闭环核心模块。

分析已发布视频的效果数据，按维度（热点来源、画风、BGM情绪、平台）聚合，
生成 ContentInsight 记录，用于优化后续热点评分和脚本生成策略。
"""
import logging
from collections import defaultdict

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from manju.db import async_session
from manju.models import ContentInsight, Hotspot, Project, PublishRecord, Script

logger = logging.getLogger(__name__)


async def _upsert_insight(db: AsyncSession, dimension: str, value: str, stats: dict):
    """更新或创建一条洞察记录。"""
    existing = (
        await db.execute(
            select(ContentInsight).where(
                ContentInsight.dimension == dimension,
                ContentInsight.dimension_value == value,
            )
        )
    ).scalar_one_or_none()

    if existing:
        for k, v in stats.items():
            setattr(existing, k, v)
    else:
        db.add(ContentInsight(dimension=dimension, dimension_value=value, **stats))


def _calc_effectiveness(avg_views: float, avg_likes: float, avg_comments: float, avg_shares: float) -> float:
    """综合效果评分 = views*0.4 + likes*0.3 + comments*0.2 + shares*0.1（归一化到0-100）。"""
    raw = avg_views * 0.4 + avg_likes * 0.3 + avg_comments * 0.2 + avg_shares * 0.1
    return round(min(raw / 100, 100.0), 2)


async def analyze_content_effectiveness():
    """分析所有已发布内容的效果，按多个维度聚合生成洞察。"""
    async with async_session() as db:
        # 获取所有有效果数据的发布记录
        records = (
            await db.execute(
                select(PublishRecord, Project, Script, Hotspot)
                .join(Project, PublishRecord.project_id == Project.id)
                .join(Script, Script.project_id == Project.id)
                .join(Hotspot, Project.hotspot_id == Hotspot.id)
                .where(PublishRecord.status == "published", PublishRecord.stats.isnot(None))
            )
        ).all()

        if not records:
            logger.info("无已发布数据，跳过分析")
            return

        # 按维度聚合
        dimensions: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
        for pub, project, script, hotspot in records:
            stats = pub.stats or {}
            entry = {
                "views": stats.get("views", 0),
                "likes": stats.get("likes", 0),
                "comments": stats.get("comments", 0),
                "shares": stats.get("shares", 0),
            }
            dimensions["source"][hotspot.source].append(entry)
            dimensions["platform"][pub.platform].append(entry)
            if script.style:
                dimensions["style"][script.style].append(entry)
            if script.bgm_mood:
                dimensions["bgm_mood"][script.bgm_mood].append(entry)

        # 写入洞察
        for dim, values in dimensions.items():
            for val, entries in values.items():
                n = len(entries)
                avg_v = sum(e["views"] for e in entries) / n
                avg_l = sum(e["likes"] for e in entries) / n
                avg_c = sum(e["comments"] for e in entries) / n
                avg_s = sum(e["shares"] for e in entries) / n
                await _upsert_insight(db, dim, val, {
                    "sample_count": n,
                    "avg_views": round(avg_v, 1),
                    "avg_likes": round(avg_l, 1),
                    "avg_comments": round(avg_c, 1),
                    "avg_shares": round(avg_s, 1),
                    "effectiveness_score": _calc_effectiveness(avg_v, avg_l, avg_c, avg_s),
                })

        await db.commit()
        logger.info(f"内容效果分析完成，覆盖 {len(records)} 条发布记录")


async def get_style_recommendations() -> dict:
    """根据洞察数据返回推荐的画风和BGM情绪。"""
    async with async_session() as db:
        insights = (
            await db.execute(
                select(ContentInsight)
                .where(ContentInsight.dimension.in_(["style", "bgm_mood"]))
                .order_by(ContentInsight.effectiveness_score.desc())
            )
        ).scalars().all()

        result = {"best_styles": [], "best_bgm_moods": []}
        for i in insights:
            if i.dimension == "style":
                result["best_styles"].append({
                    "value": i.dimension_value,
                    "score": i.effectiveness_score,
                    "samples": i.sample_count,
                })
            else:
                result["best_bgm_moods"].append({
                    "value": i.dimension_value,
                    "score": i.effectiveness_score,
                    "samples": i.sample_count,
                })
        return result


async def get_source_effectiveness() -> list[dict]:
    """返回各热点来源的效果排名。"""
    async with async_session() as db:
        insights = (
            await db.execute(
                select(ContentInsight)
                .where(ContentInsight.dimension == "source")
                .order_by(ContentInsight.effectiveness_score.desc())
            )
        ).scalars().all()
        return [
            {
                "source": i.dimension_value,
                "effectiveness_score": i.effectiveness_score,
                "avg_views": i.avg_views,
                "avg_likes": i.avg_likes,
                "sample_count": i.sample_count,
            }
            for i in insights
        ]
