from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RawHotspot:
    title: str
    source: str
    source_url: str | None = None
    heat_index: float = 0
    raw_data: dict | None = None


class BaseCrawler(ABC):
    source: str

    @abstractmethod
    async def crawl(self) -> list[RawHotspot]:
        ...
