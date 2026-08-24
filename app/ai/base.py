"""模型 Provider 抽象层 — V2 多模型路由的基础"""
from abc import ABC, abstractmethod


class ModelProvider(ABC):
    """模型接入统一接口"""

    name: str = "base"

    @abstractmethod
    async def chat(self, messages: list[dict], temperature: float = 0.6,
                   max_tokens: int = 2000, json_mode: bool = False) -> str:
        """对话补全"""

    @abstractmethod
    async def complete_with_retry(self, messages: list[dict], retries: int = 2,
                                  **kwargs) -> str:
        """带重试的对话补全"""


class ProviderRegistry:
    """Provider 注册表：按名字获取 provider"""

    _providers: dict[str, ModelProvider] = {}

    @classmethod
    def register(cls, provider: ModelProvider):
        cls._providers[provider.name] = provider

    @classmethod
    def get(cls, name: str) -> ModelProvider:
        if name not in cls._providers:
            raise KeyError(f"Model provider '{name}' 未注册。可用: {list(cls._providers)}")
        return cls._providers[name]

    @classmethod
    def list(cls) -> list[str]:
        return list(cls._providers)
