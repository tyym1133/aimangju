import logging

import httpx

from manju.config import settings
from manju.publishers.base import BasePublisher, PublishContent, PublishResult

logger = logging.getLogger(__name__)


class KuaishouPublisher(BasePublisher):
    """快手开放平台发布（需企业认证）。"""

    platform = "kuaishou"

    async def publish(self, content: PublishContent) -> PublishResult:
        try:
            async with httpx.AsyncClient() as client:
                # Step 1: 上传视频
                with open(content.video_path, "rb") as f:
                    resp = await client.post(
                        "https://open.kuaishou.com/openapi/photo/publish",
                        headers={"Authorization": f"Bearer {settings.kuaishou_access_token}"},
                        data={
                            "caption": content.title,
                            "cover": "",
                        },
                        files={"file": f},
                        timeout=300,
                    )
                    resp.raise_for_status()
                    data = resp.json()

                photo_id = data.get("data", {}).get("photo_id", "")
                return PublishResult(
                    success=True,
                    platform_video_id=photo_id,
                    publish_url=f"https://www.kuaishou.com/short-video/{photo_id}" if photo_id else None,
                )

        except Exception as e:
            logger.exception("快手发布失败")
            return PublishResult(success=False, error=str(e))
