from manju.video.base import GenerationRequest, GenerationResult, GenerationStatus, VideoGeneratorAdapter
from manju.video.factory import VideoGeneratorFactory


class MockAdapter(VideoGeneratorAdapter):
    name = "mock"

    async def submit_generation(self, request):
        return "mock-task-123"

    async def poll_status(self, task_id):
        return GenerationResult(status=GenerationStatus.COMPLETED, video_url="https://example.com/video.mp4")

    async def cancel_generation(self, task_id):
        return True


def test_factory_register_and_get():
    adapter = MockAdapter()
    VideoGeneratorFactory.register(adapter)
    assert VideoGeneratorFactory.get("mock") is adapter
    assert "mock" in VideoGeneratorFactory.available()


def test_factory_unknown_raises():
    try:
        VideoGeneratorFactory.get("nonexistent")
        assert False, "Should have raised"
    except ValueError:
        pass
