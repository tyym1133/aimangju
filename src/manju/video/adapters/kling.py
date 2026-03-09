import logging
import time

import httpx
import jwt

from manju.config import settings
from manju.video.base import (
    GenerationRequest,
    GenerationResult,
    GenerationStatus,
    VideoGeneratorAdapter,
)

logger = logging.getLogger(__name__)

KLING_API_BASE = "https://api-beijing.klingai.com/v1"


class KlingAdapter(VideoGeneratorAdapter):
    name = "kling"

    def _make_token(self) -> str:
        headers = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "iss": settings.kling_api_key,
            "exp": int(time.time()) + 1800,
            "nbf": int(time.time()) - 5,
        }
        return jwt.encode(payload, settings.kling_api_secret, headers=headers)

    def _headers(self):
        return {"Authorization": f"Bearer {self._make_token()}", "Content-Type": "application/json"}

    async def submit_generation(self, request: GenerationRequest) -> str:
        duration = "10" if request.duration > 5 else "5"
        payload = {
            "model_name": request.model_name or "kling-v2-master",
            "prompt": request.prompt,
            "duration": duration,
            "aspect_ratio": request.aspect_ratio,
            "mode": request.mode or "std",
        }
        if request.reference_image_url:
            payload["image"] = request.reference_image_url

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{KLING_API_BASE}/videos/text2video",
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            if resp.status_code != 200:
                logger.error(f"Kling API error: {resp.status_code} {resp.text[:300]}")
            resp.raise_for_status()
            data = resp.json()
        task_id = data["data"]["task_id"]
        logger.info(f"Kling task submitted: {task_id}")
        return task_id

    async def submit_image2video(self, prompt: str, image_url: str,
                                  duration: str = "5", aspect_ratio: str = "9:16",
                                  model_name: str | None = None, mode: str | None = None) -> str:
        """图生视频：用角色参考图生成视频，保证角色一致性。"""
        payload = {
            "model_name": model_name or "kling-v2-master",
            "prompt": prompt,
            "image": image_url,
            "duration": duration,
            "aspect_ratio": aspect_ratio,
            "mode": mode or "std",
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{KLING_API_BASE}/videos/image2video",
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            if resp.status_code != 200:
                logger.error(f"Kling image2video error: {resp.status_code} {resp.text[:300]}")
            resp.raise_for_status()
            data = resp.json()
        task_id = data["data"]["task_id"]
        logger.info(f"Kling image2video submitted: {task_id}")
        return task_id

    async def submit_lip_sync(self, video_url: str, audio_url: str) -> str:
        """口型同步：将 TTS 音频与视频中的人脸口型对齐。"""
        payload = {
            "input": {
                "video_url": video_url,
                "mode": "audio2video",
                "audio_url": audio_url,
            }
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{KLING_API_BASE}/videos/lip-sync",
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            if resp.status_code != 200:
                logger.error(f"Kling lip-sync error: {resp.status_code} {resp.text[:300]}")
            resp.raise_for_status()
            data = resp.json()
        task_id = data["data"]["task_id"]
        logger.info(f"Kling lip-sync submitted: {task_id}")
        return task_id

    async def poll_lip_sync(self, task_id: str) -> GenerationResult:
        """轮询口型同步任务状态。"""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{KLING_API_BASE}/videos/lip-sync/{task_id}",
                headers=self._headers(),
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()["data"]
        return self._parse_result(data)

    async def poll_status(self, task_id: str) -> GenerationResult:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{KLING_API_BASE}/videos/text2video/{task_id}",
                headers=self._headers(),
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()["data"]
        return self._parse_result(data)

    async def poll_image2video(self, task_id: str) -> GenerationResult:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{KLING_API_BASE}/videos/image2video/{task_id}",
                headers=self._headers(),
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()["data"]
        return self._parse_result(data)

    def _parse_result(self, data: dict) -> GenerationResult:
        status_map = {
            "submitted": GenerationStatus.PENDING,
            "processing": GenerationStatus.PROCESSING,
            "succeed": GenerationStatus.COMPLETED,
            "failed": GenerationStatus.FAILED,
        }
        status = status_map.get(data["task_status"], GenerationStatus.PENDING)
        video_url = None
        if status == GenerationStatus.COMPLETED:
            works = data.get("task_result", {}).get("videos", [])
            if works:
                video_url = works[0].get("url")
        return GenerationResult(
            status=status,
            video_url=video_url,
            error=data.get("task_status_msg"),
            metadata=data,
        )

    async def cancel_generation(self, task_id: str) -> bool:
        return False

    # ---- Text-to-Image ----

    async def submit_text2image(self, prompt: str, aspect_ratio: str = "9:16",
                                 model_name: str = "kling-v1", n: int = 1) -> str:
        """文生图：生成角色参考图。"""
        payload = {
            "model_name": model_name,
            "prompt": prompt,
            "n": n,
            "aspect_ratio": aspect_ratio,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{KLING_API_BASE}/images/generations",
                json=payload,
                headers=self._headers(),
                timeout=30,
            )
            if resp.status_code != 200:
                logger.error(f"Kling text2image error: {resp.status_code} {resp.text[:300]}")
            resp.raise_for_status()
            data = resp.json()
        task_id = data["data"]["task_id"]
        logger.info(f"Kling text2image submitted: {task_id}")
        return task_id

    async def poll_text2image(self, task_id: str) -> GenerationResult:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{KLING_API_BASE}/images/generations/{task_id}",
                headers=self._headers(),
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()["data"]
        status_map = {
            "submitted": GenerationStatus.PENDING,
            "processing": GenerationStatus.PROCESSING,
            "succeed": GenerationStatus.COMPLETED,
            "failed": GenerationStatus.FAILED,
        }
        status = status_map.get(data["task_status"], GenerationStatus.PENDING)
        image_url = None
        if status == GenerationStatus.COMPLETED:
            images = data.get("task_result", {}).get("images", [])
            if images:
                image_url = images[0].get("url")
        return GenerationResult(
            status=status,
            video_url=image_url,  # reuse video_url field for image URL
            error=data.get("task_status_msg"),
            metadata=data,
        )
