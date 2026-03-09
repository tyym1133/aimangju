import logging

import httpx

from manju.config import settings
from manju.video.base import (
    GenerationRequest,
    GenerationResult,
    GenerationStatus,
    VideoGeneratorAdapter,
)

logger = logging.getLogger(__name__)


class SeedanceAdapter(VideoGeneratorAdapter):
    """字节跳动Seedance视频生成适配器。"""

    name = "seedance"

    def _headers(self):
        return {
            "Authorization": f"Bearer {settings.seedance_api_key}",
            "Content-Type": "application/json",
        }

    async def submit_generation(self, request: GenerationRequest) -> str:
        payload = {
            "model": "seedance-1-lite",
            "content": request.prompt,
            "duration": int(request.duration),
            "aspect_ratio": request.aspect_ratio,
        }
        if request.reference_image_url:
            payload["first_frame_image"] = request.reference_image_url

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://ark.cn-beijing.volces.com/api/v3/contents/generations",
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
        task_id = data["id"]
        logger.info(f"Seedance task submitted: {task_id}")
        return task_id

    async def poll_status(self, task_id: str) -> GenerationResult:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://ark.cn-beijing.volces.com/api/v3/contents/generations/{task_id}",
                headers=self._headers(),
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()

        status_map = {
            "queued": GenerationStatus.PENDING,
            "running": GenerationStatus.PROCESSING,
            "succeeded": GenerationStatus.COMPLETED,
            "failed": GenerationStatus.FAILED,
        }
        status = status_map.get(data.get("status", ""), GenerationStatus.PENDING)
        video_url = None
        if status == GenerationStatus.COMPLETED:
            content = data.get("content", [])
            if content:
                video_url = content[0].get("url")

        return GenerationResult(
            status=status,
            video_url=video_url,
            error=data.get("error", {}).get("message"),
            metadata=data,
        )

    async def cancel_generation(self, task_id: str) -> bool:
        return False
