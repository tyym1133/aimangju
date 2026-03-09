import logging

import httpx

from manju.config import settings
from manju.publishers.base import BasePublisher, PublishContent, PublishResult

logger = logging.getLogger(__name__)


class DouyinPublisher(BasePublisher):
    """抖音开放平台发布（需企业认证）。"""

    platform = "douyin"

    async def publish(self, content: PublishContent) -> PublishResult:
        try:
            async with httpx.AsyncClient() as client:
                # Step 1: 初始化上传
                resp = await client.post(
                    "https://open.douyin.com/api/douyin/v1/video/init_upload/",
                    headers={"Authorization": f"Bearer {settings.douyin_access_token}"},
                    timeout=30,
                )
                resp.raise_for_status()
                upload_id = resp.json().get("data", {}).get("upload_id", "")

                # Step 2: 上传视频
                with open(content.video_path, "rb") as f:
                    resp = await client.post(
                        "https://open.douyin.com/api/douyin/v1/video/upload_part/",
                        headers={"Authorization": f"Bearer {settings.douyin_access_token}"},
                        data={"upload_id": upload_id, "part_number": 1},
                        files={"video": f},
                        timeout=300,
                    )
                    resp.raise_for_status()

                # Step 3: 完成上传
                resp = await client.post(
                    "https://open.douyin.com/api/douyin/v1/video/complete_upload/",
                    headers={"Authorization": f"Bearer {settings.douyin_access_token}"},
                    json={"upload_id": upload_id},
                    timeout=30,
                )
                resp.raise_for_status()
                video_id = resp.json().get("data", {}).get("video_id", "")

                # Step 4: 发布
                resp = await client.post(
                    "https://open.douyin.com/api/douyin/v1/video/create_video/",
                    headers={"Authorization": f"Bearer {settings.douyin_access_token}"},
                    json={
                        "video_id": video_id,
                        "text": f"{content.title} {' '.join('#' + t for t in (content.tags or []))}",
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                item_id = resp.json().get("data", {}).get("item_id", "")

                return PublishResult(
                    success=True,
                    platform_video_id=item_id,
                    publish_url=f"https://www.douyin.com/video/{item_id}" if item_id else None,
                )

        except Exception as e:
            logger.exception("抖音发布失败")
            return PublishResult(success=False, error=str(e))
