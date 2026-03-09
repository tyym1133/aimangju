"""视频生成多适配器注册测试。"""
from manju.video.factory import VideoGeneratorFactory
from manju.video.base import VideoGeneratorAdapter, GenerationResult, GenerationStatus


class MockSeedanceAdapter(VideoGeneratorAdapter):
    name = "seedance_test"
    async def submit_generation(self, request): return "task-1"
    async def poll_status(self, task_id): return GenerationResult(status=GenerationStatus.COMPLETED, video_url="url")
    async def cancel_generation(self, task_id): return True


class MockRunwayAdapter(VideoGeneratorAdapter):
    name = "runway_test"
    async def submit_generation(self, request): return "task-2"
    async def poll_status(self, task_id): return GenerationResult(status=GenerationStatus.COMPLETED, video_url="url")
    async def cancel_generation(self, task_id): return True


def test_multi_adapter_registration():
    VideoGeneratorFactory.register(MockSeedanceAdapter())
    VideoGeneratorFactory.register(MockRunwayAdapter())
    assert "seedance_test" in VideoGeneratorFactory.available()
    assert "runway_test" in VideoGeneratorFactory.available()
    assert VideoGeneratorFactory.get("seedance_test").name == "seedance_test"
    assert VideoGeneratorFactory.get("runway_test").name == "runway_test"
