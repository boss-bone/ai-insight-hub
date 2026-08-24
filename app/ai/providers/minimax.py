"""MiniMax Provider：Agent 问答（中国平台端点 + <think> 推理块去除）。

注意：
- 中国平台 Key（sk-api 前缀）必须配 api.minimaxi.com；用错端点会 401。
- MiniMax M2.5 返回内容可能含 <think>...</think> 推理块，此处统一去除。
"""
import re

from openai import OpenAI

from app.ai.base import ModelProvider
from app.config import settings


class MiniMaxProvider(ModelProvider):
    name = "minimax"

    def __init__(self):
        self._client = OpenAI(
            api_key=settings.minimax_api_key or "sk-no-key",
            base_url=settings.minimax_base_url,
            timeout=120,
            max_retries=1,
        )
        self.model = settings.minimax_model or "MiniMax-M2.5"

    def is_available(self) -> bool:
        return bool(settings.minimax_api_key)

    def chat(self, messages, temperature=0.7, max_tokens=None) -> str:
        kwargs = {"model": self.model, "messages": messages, "temperature": temperature}
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        resp = self._client.chat.completions.create(**kwargs)
        content = resp.choices[0].message.content or ""
        # 去除 <think> 推理块
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.S)
        return content.strip()
