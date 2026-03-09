import logging
import os
from pathlib import Path

import anthropic
import httpx
import oss2
from fastapi import APIRouter

from manju.config import settings

router = APIRouter(prefix="/settings", tags=["settings"])
logger = logging.getLogger(__name__)

ENV_PATH = Path(__file__).resolve().parents[3] / ".env"

# 所有可配置的密钥字段
KEY_FIELDS = {
    "anthropic_api_key": "Claude API",
    "deepseek_api_key": "DeepSeek API",
    "kling_api_key": "可灵 Access Key",
    "kling_api_secret": "可灵 Secret Key",
    "seedance_api_key": "Seedance视频生成",
    "runway_api_key": "Runway视频生成",
    "bilibili_access_token": "B站开放平台",
    "douyin_access_token": "抖音开放平台",
    "kuaishou_access_token": "快手开放平台",
    "oss_access_key_id": "阿里云OSS AccessKey ID",
    "oss_access_key_secret": "阿里云OSS AccessKey Secret",
    "oss_bucket_name": "OSS Bucket名称",
    "oss_endpoint": "OSS Endpoint",
    "openai_compatible_api_key": "OpenAI兼容API密钥",
    "openai_compatible_base_url": "OpenAI兼容API地址",
    "openai_compatible_model": "OpenAI兼容模型名",
    "llm_provider": "LLM提供商",
    "video_generator_primary": "主视频生成器",
    "video_generator_fallback": "备用视频生成器",
    "enable_lip_sync": "启用口型同步",
}


def _mask(value: str) -> str:
    if not value or len(value) <= 8:
        return "*" * len(value) if value else ""
    return value[:4] + "*" * (len(value) - 8) + value[-4:]


@router.get("/keys")
async def list_keys():
    """列出所有API密钥配置（脱敏显示）。"""
    result = {}
    for field, label in KEY_FIELDS.items():
        value = getattr(settings, field, "")
        # Boolean fields
        if field == "enable_lip_sync":
            result[field] = {"label": label, "value": str(value), "configured": True}
        # 非敏感字段直接显示
        elif field in ("oss_bucket_name", "oss_endpoint", "openai_compatible_base_url",
                     "openai_compatible_model", "llm_provider", "video_generator_primary",
                     "video_generator_fallback"):
            result[field] = {"label": label, "value": value, "configured": bool(value)}
        else:
            result[field] = {"label": label, "value": _mask(value), "configured": bool(value)}
    return result


@router.put("/keys")
async def update_keys(updates: dict[str, str]):
    """更新API密钥配置（运行时生效 + 持久化到.env）。"""
    updated = []
    for field, value in updates.items():
        if field not in KEY_FIELDS:
            continue
        # Handle boolean fields
        if field == "enable_lip_sync":
            setattr(settings, field, value in ("true", "True", "1", True))
        else:
            setattr(settings, field, value)
        updated.append(field)

    # 持久化到 .env 文件
    if updated:
        _save_to_env(updates)

    # 如果更新了LLM相关配置，重新初始化LLM
    llm_fields = {"anthropic_api_key", "deepseek_api_key", "openai_compatible_api_key",
                   "openai_compatible_base_url", "openai_compatible_model", "llm_provider"}
    if llm_fields & set(updated):
        _reinit_llm()

    return {"updated": updated}


def _save_to_env(updates: dict[str, str]):
    """将配置写入 .env 文件。"""
    # 读取现有内容
    lines = []
    if ENV_PATH.exists():
        lines = ENV_PATH.read_text().splitlines()

    env_keys_written = set()
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key = stripped.split("=", 1)[0]
        env_key = key.upper()
        field = key.lower()
        if field in updates:
            lines[i] = f"{env_key}={updates[field]}"
            env_keys_written.add(field)

    # 追加新的 key
    for field, value in updates.items():
        if field not in KEY_FIELDS or field in env_keys_written:
            continue
        lines.append(f"{field.upper()}={value}")

    ENV_PATH.write_text("\n".join(lines) + "\n")


def _reinit_llm():
    from manju.generators.llm_client import ClaudeLLMClient, LLMFactory, OpenAICompatibleLLMClient
    LLMFactory.register(ClaudeLLMClient())
    if settings.deepseek_api_key:
        LLMFactory.register(OpenAICompatibleLLMClient(
            api_key=settings.deepseek_api_key,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            client_name="deepseek",
        ))
    if settings.openai_compatible_api_key and settings.openai_compatible_base_url:
        LLMFactory.register(OpenAICompatibleLLMClient(
            api_key=settings.openai_compatible_api_key,
            base_url=settings.openai_compatible_base_url,
            model=settings.openai_compatible_model,
        ))
    if settings.llm_provider:
        LLMFactory.set_default(settings.llm_provider)


@router.post("/keys/test/{service}")
async def test_key(service: str):
    """测试指定服务的API密钥连通性。"""
    testers = {
        "anthropic": _test_anthropic,
        "deepseek": _test_deepseek,
        "kling": _test_kling,
        "seedance": _test_seedance,
        "runway": _test_runway,
        "bilibili": _test_bilibili,
        "douyin": _test_douyin,
        "kuaishou": _test_kuaishou,
        "oss": _test_oss,
        "openai_compatible": _test_openai_compatible,
    }
    tester = testers.get(service)
    if not tester:
        return {"success": False, "error": f"未知服务: {service}，可用: {list(testers)}"}
    try:
        result = await tester()
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


async def _test_anthropic() -> dict:
    if not settings.anthropic_api_key:
        return {"success": False, "error": "未配置 anthropic_api_key"}
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    resp = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=10,
        messages=[{"role": "user", "content": "hi"}],
    )
    return {"success": True, "detail": f"模型响应正常，model={resp.model}"}


async def _test_deepseek() -> dict:
    if not settings.deepseek_api_key:
        return {"success": False, "error": "未配置 deepseek_api_key"}
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.deepseek.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.deepseek_api_key}"},
            json={"model": "deepseek-chat", "max_tokens": 10, "messages": [{"role": "user", "content": "hi"}]},
            timeout=30,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        if resp.status_code == 200:
            return {"success": True, "detail": "DeepSeek API响应正常"}
        return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}


async def _test_kling() -> dict:
    if not settings.kling_api_key or not settings.kling_api_secret:
        return {"success": False, "error": "未配置 kling_api_key 或 kling_api_secret"}
    import time, jwt
    headers = {"alg": "HS256", "typ": "JWT"}
    payload = {"iss": settings.kling_api_key, "exp": int(time.time()) + 1800, "nbf": int(time.time()) - 5}
    token = jwt.encode(payload, settings.kling_api_secret, headers=headers)
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api-beijing.klingai.com/v1/videos/text2video",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        return {"success": True, "detail": f"API可达，HTTP {resp.status_code}"}


async def _test_bilibili() -> dict:
    if not settings.bilibili_access_token:
        return {"success": False, "error": "未配置 bilibili_access_token"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://member.bilibili.com/x/vupre/web/archive/pre",
            headers={"Authorization": f"Bearer {settings.bilibili_access_token}"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        return {"success": True, "detail": f"API可达，HTTP {resp.status_code}"}


async def _test_oss() -> dict:
    if not settings.oss_access_key_id or not settings.oss_access_key_secret:
        return {"success": False, "error": "未配置 OSS AccessKey"}
    try:
        auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
        bucket = oss2.Bucket(auth, settings.oss_endpoint, settings.oss_bucket_name)
        # 尝试列出bucket中的对象（最多1个）来验证连通性
        result = bucket.list_objects(max_keys=1)
        return {"success": True, "detail": f"OSS连接正常，bucket={settings.oss_bucket_name}"}
    except oss2.exceptions.OssError as e:
        return {"success": False, "error": f"OSS错误: {e.message}"}


async def _test_openai_compatible() -> dict:
    if not settings.openai_compatible_api_key or not settings.openai_compatible_base_url:
        return {"success": False, "error": "未配置 OpenAI兼容API密钥或地址"}
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.openai_compatible_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_compatible_api_key}"},
            json={
                "model": settings.openai_compatible_model or "gpt-3.5-turbo",
                "max_tokens": 10,
                "messages": [{"role": "user", "content": "hi"}],
            },
            timeout=30,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        if resp.status_code == 200:
            return {"success": True, "detail": "API响应正常"}
        return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}


async def _test_seedance() -> dict:
    if not settings.seedance_api_key:
        return {"success": False, "error": "未配置 seedance_api_key"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://ark.cn-beijing.volces.com/api/v3/models",
            headers={"Authorization": f"Bearer {settings.seedance_api_key}"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        return {"success": True, "detail": f"API可达，HTTP {resp.status_code}"}


async def _test_runway() -> dict:
    if not settings.runway_api_key:
        return {"success": False, "error": "未配置 runway_api_key"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.dev.runwayml.com/v1/tasks",
            headers={"Authorization": f"Bearer {settings.runway_api_key}"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        return {"success": True, "detail": f"API可达，HTTP {resp.status_code}"}


async def _test_douyin() -> dict:
    if not settings.douyin_access_token:
        return {"success": False, "error": "未配置 douyin_access_token"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://open.douyin.com/oauth/userinfo/",
            headers={"Authorization": f"Bearer {settings.douyin_access_token}"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        return {"success": True, "detail": f"API可达，HTTP {resp.status_code}"}


async def _test_kuaishou() -> dict:
    if not settings.kuaishou_access_token:
        return {"success": False, "error": "未配置 kuaishou_access_token"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://open.kuaishou.com/openapi/user_info",
            headers={"Authorization": f"Bearer {settings.kuaishou_access_token}"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            return {"success": False, "error": f"认证失败: HTTP {resp.status_code}"}
        return {"success": True, "detail": f"API可达，HTTP {resp.status_code}"}
