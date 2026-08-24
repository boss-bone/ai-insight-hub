"""DeepSeek Provider：批量整合/翻译/概念（openai SDK，deepseek-chat）。"""
from openai import OpenAI

from app.ai.base import ModelProvider
from app.config import settings

_DEEPSEEK_BASE = "https://api.deepseek.com"


class DeepSeekProvider(ModelProvider):
    name = "deepseek"

    def __init__(self):
        self._client = OpenAI(
            api_key=settings.deepseek_api_key or "sk-no-key",
            base_url=_DEEPSEEK_BASE,
            timeout=120,
            max_retries=1,
        )
        self.model = settings.deepseek_model or "deepseek-chat"

    def is_available(self) -> bool:
        return bool(settings.deepseek_api_key)

    def chat(self, messages, temperature=0.7, max_tokens=None) -> str:
        kwargs = {"model": self.model, "messages": messages, "temperature": temperature}
        if max_tokens:
            kwargs["max_tokens"] = max_tokens
        resp = self._client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""
