import json
import logging
import re
from abc import ABC, abstractmethod

import anthropic
import httpx

from manju.config import settings

logger = logging.getLogger(__name__)


def _repair_json(text: str) -> dict:
    """尝试从LLM输出中提取并修复JSON。"""
    # 提取 ```json ... ``` 块
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    text = text.strip()
    # 替换中文引号为「」避免破坏JSON结构
    text = text.replace('\u201c', '「').replace('\u201d', '」')
    text = text.replace('\u2018', '『').replace('\u2019', '』')
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 修复JSON值内部未转义的双引号
    text = _fix_unescaped_quotes(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 常见修复：去掉尾部多余逗号
    fixed = re.sub(r',\s*([}\]])', r'\1', text)
    try:
        return json.loads(fixed)
    except json.JSONDecodeError:
        pass
    # 截断到最后一个完整的 } 或 ]
    for end_char in ['}', ']']:
        idx = text.rfind(end_char)
        if idx > 0:
            try:
                return json.loads(text[:idx + 1])
            except json.JSONDecodeError:
                continue
    raise json.JSONDecodeError("Cannot parse LLM output as JSON", text, 0)


def _fix_unescaped_quotes(text: str) -> str:
    """Fix unescaped double quotes inside JSON string values."""
    result = []
    i = 0
    in_string = False
    while i < len(text):
        ch = text[i]
        if ch == '\\' and in_string:
            result.append(ch)
            i += 1
            if i < len(text):
                result.append(text[i])
            i += 1
            continue
        if ch == '"':
            if not in_string:
                in_string = True
                result.append(ch)
            else:
                # Check if this quote ends the string value:
                # Look ahead past whitespace for : , } ]
                rest = text[i + 1:].lstrip()
                if not rest or rest[0] in ':,}]\n':
                    in_string = False
                    result.append(ch)
                else:
                    # Unescaped quote inside string — escape it
                    result.append('\\"')
        else:
            result.append(ch)
        i += 1
    return ''.join(result)


class BaseLLMClient(ABC):
    """LLM抽象基类，支持多模型切换。"""

    name: str

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        ...

    async def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        text = await self.generate(system_prompt, user_prompt)
        # Dump full output for debugging
        import tempfile, os
        dump_path = os.path.join(tempfile.gettempdir(), "llm_output_debug.txt")
        with open(dump_path, "w", encoding="utf-8") as f:
            f.write(text)
        logger.info(f"LLM output dumped to {dump_path} ({len(text)} chars)")
        try:
            return _repair_json(text)
        except json.JSONDecodeError:
            logger.error(f"LLM output is not valid JSON. Full output:\n{text}")
            raise json.JSONDecodeError(
                f"Cannot parse LLM output as JSON. Raw output (first 200 chars): {text[:200]}",
                text, 0,
            )


class ClaudeLLMClient(BaseLLMClient):
    name = "claude"

    def __init__(self):
        self._client: anthropic.AsyncAnthropic | None = None

    def _get_client(self) -> anthropic.AsyncAnthropic:
        if self._client is None:
            self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client

    async def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        client = self._get_client()
        response = await client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text


class OpenAICompatibleLLMClient(BaseLLMClient):
    """兼容OpenAI API格式的客户端（支持DeepSeek、通义千问等）。"""

    name = "openai_compatible"

    def __init__(self, api_key: str, base_url: str, model: str, client_name: str | None = None):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        if client_name:
            self.name = client_name

    async def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "max_tokens": max_tokens,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=120,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            if not content or not content.strip():
                raise ValueError(f"LLM returned empty content. Full response: {data}")
            return content


class LLMFactory:
    """LLM工厂，管理多个LLM客户端。"""

    _clients: dict[str, BaseLLMClient] = {}
    _default: str = "claude"

    @classmethod
    def register(cls, client: BaseLLMClient):
        cls._clients[client.name] = client

    @classmethod
    def get(cls, name: str | None = None) -> BaseLLMClient:
        name = name or cls._default
        if name not in cls._clients:
            raise ValueError(f"未知LLM: {name}，可用: {list(cls._clients)}")
        return cls._clients[name]

    @classmethod
    def set_default(cls, name: str):
        cls._default = name


# 默认注册Claude
LLMFactory.register(ClaudeLLMClient())
