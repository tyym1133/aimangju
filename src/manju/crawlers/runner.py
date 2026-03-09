import logging

from simhash import Simhash
from sqlalchemy import select

from manju.crawlers.base import RawHotspot
from manju.crawlers.baidu import BaiduCrawler
from manju.crawlers.douyin import DouyinCrawler
from manju.crawlers.weibo import WeiboCrawler
from manju.crawlers.zhihu import ZhihuCrawler
from manju.db import async_session
from manju.models import Hotspot

logger = logging.getLogger(__name__)

ALL_CRAWLERS = [WeiboCrawler(), DouyinCrawler(), BaiduCrawler(), ZhihuCrawler()]


def compute_simhash(text: str) -> str:
    return str(Simhash(text).value)


def is_duplicate(new_hash: str, existing_hashes: list[str], threshold: int = 3) -> bool:
    new = Simhash(int(new_hash))
    for h in existing_hashes:
        if new.distance(Simhash(int(h))) <= threshold:
            return True
    return False


async def score_hotspot_with_llm(title: str) -> float:
    """用LLM评估热点是否适合做漫剧，返回0-10分。无API key时跳过。"""
    from manju.config import settings
    if not settings.anthropic_api_key or settings.anthropic_api_key.startswith("your"):
        return 5.0  # 无有效key，返回默认分
    try:
        from manju.generators.llm_client import LLMFactory

        llm = LLMFactory.get()
        result = await llm.generate_json(
            system_prompt="你是一个内容评估专家。评估热点话题是否适合改编为短视频漫剧。输出严格JSON。",
            user_prompt=f"""评估以下热点话题改编为1-2分钟漫剧的适合度：

话题：{title}

评分标准（0-10分）：
- 是否有故事性/冲突/反转（3分）
- 是否有情感共鸣（2分）
- 是否适合视觉化表现（2分）
- 是否有话题热度和讨论空间（2分）
- 是否适合大众传播（1分）

输出JSON：{{"score": 7.5, "reason": "简短理由"}}""",
        )
        return float(result.get("score", 5.0))
    except Exception:
        logger.exception(f"LLM scoring failed for: {title}")
        return 5.0  # 默认中等分数


def compute_composite_score(
    heat_index: float, cross_platform_count: int, content_score: float,
    source_boost: float = 1.0,
) -> float:
    """综合评分 = 热度(归一化) × 跨平台次数 × 内容适合度 × 来源效果加成"""
    normalized_heat = min(heat_index / 1_000_000, 10.0)  # 归一化到0-10
    return normalized_heat * cross_platform_count * (content_score / 10.0) * source_boost


async def _get_source_boost(source: str) -> float:
    """根据历史效果数据获取来源加成系数。"""
    try:
        from manju.db import async_session
        from manju.models import ContentInsight
        async with async_session() as db:
            insight = (
                await db.execute(
                    select(ContentInsight).where(
                        ContentInsight.dimension == "source",
                        ContentInsight.dimension_value == source,
                    )
                )
            ).scalar_one_or_none()
            if insight and insight.sample_count >= 3:
                # 效果好的来源加成1.0-2.0，差的降权0.5-1.0
                return max(0.5, min(2.0, insight.effectiveness_score / 50.0 + 0.5))
    except Exception:
        pass
    return 1.0


async def run_all_crawlers():
    all_items: list[RawHotspot] = []
    for crawler in ALL_CRAWLERS:
        try:
            items = await crawler.crawl()
            all_items.extend(items)
            logger.info(f"{crawler.source}: 抓取到 {len(items)} 条热点")
        except Exception:
            logger.exception(f"爬虫 {crawler.source} 失败")

    # 统计跨平台出现次数
    title_sources: dict[str, set[str]] = {}
    for item in all_items:
        title_sources.setdefault(item.title, set()).add(item.source)

    async with async_session() as db:
        result = await db.execute(select(Hotspot.simhash).where(Hotspot.simhash.isnot(None)))
        existing_hashes = [r[0] for r in result.all()]

        saved = 0
        for item in all_items:
            sh = compute_simhash(item.title)
            if is_duplicate(sh, existing_hashes):
                continue

            # LLM评分
            content_score = await score_hotspot_with_llm(item.title)
            cross_count = len(title_sources.get(item.title, {item.source}))
            source_boost = await _get_source_boost(item.source)
            composite = compute_composite_score(item.heat_index, cross_count, content_score, source_boost)

            hotspot = Hotspot(
                title=item.title,
                source=item.source,
                source_url=item.source_url,
                heat_index=item.heat_index,
                cross_platform_count=cross_count,
                content_score=content_score,
                simhash=sh,
                raw_data=item.raw_data,
                score=composite,
            )
            db.add(hotspot)
            existing_hashes.append(sh)
            saved += 1

        await db.commit()
        logger.info(f"保存 {saved} 条新热点（从 {len(all_items)} 条去重）")
