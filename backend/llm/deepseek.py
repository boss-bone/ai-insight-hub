"""DeepSeek 模型客户端（OpenAI 兼容 HTTP 实现，不依赖 openai SDK）。"""
from __future__ import annotations

import json
import time
from typing import Dict, List

import httpx

from ..config import config
from .base import LLMClient


class DeepSeekClient(LLMClient):
    name = "deepseek"

    def __init__(self, api_key: str, model: str | None = None,
                 base_url: str | None = None):
        self.api_key = api_key
        llm_cfg = config.llm
        self.model = model or llm_cfg.get("model", "deepseek-chat")
        self.base_url = base_url or llm_cfg.get(
            "base_url", "https://api.deepseek.com/v1/chat/completions"
        )
        self.timeout = llm_cfg.get("timeout", 60)
        self.max_retries = llm_cfg.get("max_retries", 2)

    def chat(self, messages: List[Dict[str, str]], *,
             temperature: float = 0.3, max_tokens: int = 2048,
             json_mode: bool = False) -> str:
        payload: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = httpx.post(
                    self.base_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=self.timeout,
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"].strip()
            except Exception as e:  # noqa: BLE001
                last_err = e
                if attempt < self.max_retries:
                    time.sleep(2 ** attempt)  # 指数退避 1s, 2s
        raise RuntimeError(f"DeepSeek API 调用失败: {last_err}")

    def health_check(self) -> bool:
        try:
            self.chat(
                [{"role": "user", "content": "ping"}],
                max_tokens=1, temperature=0,
            )
            return True
        except Exception:  # noqa: BLE001
            return False


def parse_json_response(text: str) -> dict:
    """宽容解析模型返回的 JSON（处理 ```json 包裹等情况）。"""
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`")
        if t.lower().startswith("json"):
            t = t[4:]
        t = t.strip()
    # 截取第一个 { 到最后一个 }
    start, end = t.find("{"), t.rfind("}")
    if start >= 0 and end > start:
        t = t[start:end + 1]
    return json.loads(t)
