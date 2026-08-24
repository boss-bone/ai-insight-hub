"""MiniMax Provider（OpenAI 协议兼容）— V1 Agent 问答
接入：MiniMax Coding Plan (TokenPlanStarter) 专用 Key
端点：https://api.minimaxi.com/v1（中国平台，OpenAI 兼容）
注意：MiniMax 不支持 /models 查询，模型名需硬编码
"""
import asyncio
import logging
import re

from openai import AsyncOpenAI

from app.ai.base import ModelProvider, ProviderRegistry
from app.config import settings

logger = logging.getLogger(__name__)


class MiniMaxProvider(ModelProvider):
    name = "minimax"

    def __init__(self):
        self._client: AsyncOpenAI | None = None
        self.model = settings.minimax_model  # MiniMax-M2.5

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not settings.minimax_api_key:
                raise RuntimeError("缺少 MINIMAX_API_KEY（Coding Plan 专用 Key），请在 .env 配置")
            self._client = AsyncOpenAI(
                api_key=settings.minimax_api_key,
                base_url=settings.minimax_base_url,
            )
        return self._client

    async def chat(self, messages, temperature=0.6, max_tokens=2000, json_mode=False):
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = resp.choices[0].message.content or ""
        # 去除 MiniMax <think>...</think> 内部推理块，只返回正式回答
        content = re.sub(r"<think>[\s\S]*?</think>\s*", "", content).strip()
        return content

    async def complete_with_retry(self, messages, retries=2, **kwargs):
        delay = 1
        for attempt in range(retries + 1):
            try:
                return await self.chat(messages, **kwargs)
            except Exception as e:
                logger.warning("MiniMax 调用失败(第%d次): %s", attempt + 1, e)
                if attempt < retries:
                    await asyncio.sleep(delay)
                    delay *= 4
        raise RuntimeError("MiniMax 调用重试后仍失败")


# 注册
ProviderRegistry.register(MiniMaxProvider())
