from manju.video.base import VideoGeneratorAdapter


class VideoGeneratorFactory:
    _adapters: dict[str, VideoGeneratorAdapter] = {}

    @classmethod
    def register(cls, adapter: VideoGeneratorAdapter):
        cls._adapters[adapter.name] = adapter

    @classmethod
    def get(cls, name: str) -> VideoGeneratorAdapter:
        if name not in cls._adapters:
            raise ValueError(f"Unknown video generator: {name}. Available: {list(cls._adapters)}")
        return cls._adapters[name]

    @classmethod
    def available(cls) -> list[str]:
        return list(cls._adapters.keys())
