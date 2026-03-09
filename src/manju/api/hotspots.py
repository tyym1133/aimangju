from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from manju.db import get_db
from manju.models import Hotspot
from manju.schemas import HotspotOut
from manju.tasks import crawl_hotspots

router = APIRouter(prefix="/hotspots", tags=["hotspots"])


@router.get("/", response_model=list[HotspotOut])
async def list_hotspots(limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Hotspot).order_by(Hotspot.score.desc()).limit(limit))
    return result.scalars().all()


@router.post("/crawl")
async def trigger_crawl():
    crawl_hotspots.delay()
    return {"status": "crawl_triggered"}
