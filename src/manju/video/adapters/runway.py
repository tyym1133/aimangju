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


class RunwayAdapter(VideoGeneratorAdapter):
    """Runway Gen-3 视频生成适配器。"""

    name = "runway"

    def _headers(self):
        return {
            "Authorization": f"Bearer {settings.runway_api_key}",
            "Content-Type": "application/json",
            "X-Runway-Version": "2024-11-06",
        }

    async def submit_generation(self, request: GenerationRequest) -> str:
        payload = {
            "promptText": request.prompt,
            "model": "gen3a_turbo",
            "duration": min(int(request.duration), 10),
            "ratio": "9:16" if request.aspect_ratio == "9:16" else "16:9",
        }
        if request.reference_image_url:
            payload["promptImage"] = request.reference_image_url

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.dev.runwayml.com/v1/image_to_video",
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
        task_id = data["id"]
        logger.info(f"Runway task submitted: {task_id}")
        return task_id

    async def poll_status(self, task_id: str) -> GenerationResult:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://api.dev.runwayml.com/v1/tasks/{task_id}",
                headers=self._headers(),
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()

        status_map = {
            "PENDING": GenerationStatus.PENDING,
            "THROTTLED": GenerationStatus.PENDING,
            "RUNNING": GenerationStatus.PROCESSING,
            "SUCCEEDED": GenerationStatus.COMPLETED,
            "FAILED": GenerationStatus.FAILED,
        }
        status = status_map.get(data.get("status", ""), GenerationStatus.PENDING)
        video_url = None
        if status == GenerationStatus.COMPLETED:
            output = data.get("output", [])
            if output:
                video_url = output[0]

        return GenerationResult(
            status=status,
            video_url=video_url,
            error=data.get("failure"),
            metadata=data,
        )

    async def cancel_generation(self, task_id: str) -> bool:
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.delete(
                    f"https://api.dev.runwayml.com/v1/tasks/{task_id}",
                    headers=self._headers(),
                    timeout=10,
                )
                return resp.status_code == 200
        except Exception:
            return False
