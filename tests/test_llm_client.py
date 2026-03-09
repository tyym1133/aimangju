import pytest

from manju.generators.llm_client import BaseLLMClient, ClaudeLLMClient, LLMFactory


class MockLLMClient(BaseLLMClient):
    name = "mock_llm"

    async def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        return '{"result": "test"}'


def test_llm_factory_register_and_get():
    mock = MockLLMClient()
    LLMFactory.register(mock)
    assert LLMFactory.get("mock_llm") is mock


def test_llm_factory_default():
    # Claude应该是默认注册的
    client = LLMFactory.get("claude")
    assert isinstance(client, ClaudeLLMClient)


def test_llm_factory_set_default():
    mock = MockLLMClient()
    LLMFactory.register(mock)
    LLMFactory.set_default("mock_llm")
    assert LLMFactory.get() is mock
    # 恢复默认
    LLMFactory.set_default("claude")


def test_llm_factory_unknown_raises():
    with pytest.raises(ValueError, match="未知LLM"):
        LLMFactory.get("nonexistent_llm")


@pytest.mark.asyncio
async def test_mock_llm_generate_json():
    mock = MockLLMClient()
    result = await mock.generate_json("system", "user")
    assert result == {"result": "test"}
