import logging

import httpx

from manju.config import settings
from manju.publishers.base import BasePublisher, PublishContent, PublishResult

logger = logging.getLogger(__name__)


class BilibiliPublisher(BasePublisher):
    platform = "bilibili"

    async def publish(self, content: PublishContent) -> PublishResult:
        """Upload video to Bilibili via open platform API."""
        try:
            async with httpx.AsyncClient() as client:
                # Step 1: Pre-upload to get upload URL
                resp = await client.get(
                    "https://member.bilibili.com/preupload",
                    params={"name": f"{content.title}.mp4", "r": "upos", "profile": "ugcupos/bup"},
                    headers={"Authorization": f"Bearer {settings.bilibili_access_token}"},
                    timeout=30,
                )
                resp.raise_for_status()
                preupload = resp.json()

                # Step 2: Upload video file
                upload_url = preupload.get("url", "")
                with open(content.video_path, "rb") as f:
                    resp = await client.put(upload_url, content=f.read(), timeout=300)

                # Step 3: Submit video info
                submit_data = {
                    "title": content.title,
                    "desc": content.description,
                    "tag": ",".join(content.tags or ["漫剧", "AI"]),
                    "tid": 27,  # 综合 category
                    "copyright": 1,
                    "videos": [{"filename": preupload.get("upos_uri", ""), "title": content.title}],
                }
                resp = await client.post(
                    "https://member.bilibili.com/x/vu/web/add/v3",
                    json=submit_data,
                    headers={"Authorization": f"Bearer {settings.bilibili_access_token}"},
                    timeout=30,
                )
                resp.raise_for_status()
                result = resp.json()

                bvid = result.get("data", {}).get("bvid", "")
                return PublishResult(
                    success=True,
                    platform_video_id=bvid,
                    publish_url=f"https://www.bilibili.com/video/{bvid}" if bvid else None,
                )

        except Exception as e:
            logger.exception("Bilibili publish failed")
            return PublishResult(success=False, error=str(e))
