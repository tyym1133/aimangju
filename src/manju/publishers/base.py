from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PublishContent:
    title: str
    description: str
    video_path: str
    tags: list[str] | None = None
    cover_image_path: str | None = None


@dataclass
class PublishResult:
    success: bool
    platform_video_id: str | None = None
    publish_url: str | None = None
    error: str | None = None


class BasePublisher(ABC):
    platform: str

    @abstractmethod
    async def publish(self, content: PublishContent) -> PublishResult:
        ...
