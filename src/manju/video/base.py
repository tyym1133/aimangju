from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class GenerationStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class GenerationRequest:
    prompt: str
    duration: float = 5.0
    reference_image_url: str | None = None
    aspect_ratio: str = "9:16"  # vertical for short video
    style: str | None = None
    model_name: str | None = None  # e.g. kling-v2
    mode: str | None = None  # e.g. std / pro


@dataclass
class GenerationResult:
    status: GenerationStatus
    video_url: str | None = None
    error: str | None = None
    metadata: dict | None = None


class VideoGeneratorAdapter(ABC):
    name: str

    @abstractmethod
    async def submit_generation(self, request: GenerationRequest) -> str:
        """Submit a generation task, return external task ID."""
        ...

    @abstractmethod
    async def poll_status(self, task_id: str) -> GenerationResult:
        """Poll the status of a generation task."""
        ...

    @abstractmethod
    async def cancel_generation(self, task_id: str) -> bool:
        """Cancel a generation task."""
        ...

    async def submit_image2video(self, prompt: str, image_url: str,
                                  duration: str = "5", aspect_ratio: str = "9:16",
                                  model_name: str | None = None, mode: str | None = None) -> str:
        """Submit image-to-video generation. Override in adapters that support it."""
        raise NotImplementedError(f"{self.name} does not support image2video")

    async def poll_image2video(self, task_id: str) -> "GenerationResult":
        """Poll image-to-video task. Override in adapters that support it."""
        return await self.poll_status(task_id)

    async def submit_lip_sync(self, video_url: str, audio_url: str) -> str:
        """Submit lip-sync task. Override in adapters that support it."""
        raise NotImplementedError(f"{self.name} does not support lip-sync")

    async def poll_lip_sync(self, task_id: str) -> "GenerationResult":
        """Poll lip-sync task. Override in adapters that support it."""
        return await self.poll_status(task_id)
