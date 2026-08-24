"""LLM 客户端工厂：按配置创建模型实例，未配置 Key 时自动降级 Mock。"""
from __future__ import annotations

from ..config import config
from .base import LLMClient
from .deepseek import DeepSeekClient
from .mock import MockClient

_client: LLMClient | None = None


def get_client() -> LLMClient:
    global _client
    if _client is None:
        api_key = config.api_key()
        if api_key:
            _client = DeepSeekClient(api_key)
        else:
            _client = MockClient()
    return _client


def is_mock() -> bool:
    return get_client().name == "mock"


def reset_client() -> None:
    global _client
    _client = None
