"""DeepSeek Provider（OpenAI 协议兼容）— V1 批量处理"""
import asyncio
import logging

from openai import AsyncOpenAI

from app.ai.base import ModelProvider, ProviderRegistry
from app.config import settings

logger = logging.getLogger(__name__)


class DeepSeekProvider(ModelProvider):
    name = "deepseek"

    def __init__(self):
        self._client: AsyncOpenAI | None = None
        self.model = settings.deepseek_model

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not settings.deepseek_api_key:
                raise RuntimeError("缺少 DEEPSEEK_API_KEY，请在 .env 配置")
            self._client = AsyncOpenAI(
                api_key=settings.deepseek_api_key,
                base_url="https://api.deepseek.com/v1",
            )
        return self._client

    async def chat(self, messages, temperature=0.6, max_tokens=2000, json_mode=False):
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"} if json_mode else None,
        )
        return resp.choices[0].message.content or ""

    async def complete_with_retry(self, messages, retries=2, **kwargs):
        delay = 1
        for attempt in range(retries + 1):
            try:
                return await self.chat(messages, **kwargs)
            except Exception as e:
                logger.warning("DeepSeek 调用失败(第%d次): %s", attempt + 1, e)
                if attempt < retries:
                    await asyncio.sleep(delay)
                    delay *= 4
        raise RuntimeError("DeepSeek 调用重试后仍失败")


# 注册
ProviderRegistry.register(DeepSeekProvider())
