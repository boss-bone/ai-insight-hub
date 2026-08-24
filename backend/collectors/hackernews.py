"""Hacker News 采集器（官方 Firebase API）。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List

import httpx

from ..config import config
from .base import BaseCollector, RawItem

# AI 相关关键词预筛（兼顾中英文）
AI_KEYWORDS = [
    "ai", "artificial intelligence", "machine learning", "deep learning",
    "llm", "gpt", "openai", "anthropic", "claude", "gemini", "deepseek",
    "qwen", "llama", "mistral", "transformer", "neural", "model", "agent",
    "chatbot", "diffusion", "token", "embedding", "推理", "大模型", "智能体",
    "人工智能", "机器学习", "深度学习", "多模态", "微调", "提示词",
]


class HackerNewsCollector(BaseCollector):
    source_type = "api"
    _base = "https://hacker-news.firebaseio.com/v0"

    async def fetch(self) -> List[RawItem]:
        timeout = config.collector.get("request_timeout", 15)
        max_items = int(self.cfg.get("max_items", config.collector.get("max_items_per_source", 30)))
        headers = config.collector.get("http_headers", {})

        async with httpx.AsyncClient(headers=headers, timeout=timeout) as client:
            resp = await client.get(f"{self._base}/topstories.json")
            resp.raise_for_status()
            story_ids = resp.json()[: max_items * 3]

            items: List[RawItem] = []
            for sid in story_ids:
                try:
                    sresp = await client.get(f"{self._base}/item/{sid}.json")
                    sresp.raise_for_status()
                    story = sresp.json()
                except Exception:  # noqa: BLE001
                    continue
                if not story or story.get("type") != "story":
                    continue
                title = (story.get("title") or "").strip()
                url = story.get("url") or f"https://news.ycombinator.com/item?id={sid}"
                text = (story.get("text") or "")[:500]

                # AI 相关性预筛（title + text 含关键词）
                if not self._is_ai_relevant(title + " " + text):
                    continue

                ts = story.get("time")
                published = (
                    datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
                    if ts else ""
                )
                items.append(RawItem(
                    source_id=self.source_id,
                    source_name=self.source_name,
                    title=title,
                    url=url,
                    summary=self._strip_html(text),
                    published_at=published,
                    extra={"score": story.get("score", 0), "hn_id": sid},
                ))
                if len(items) >= max_items:
                    break
        return items

    @staticmethod
    def _is_ai_relevant(text: str) -> bool:
        t = text.lower()
        return any(kw in t for kw in AI_KEYWORDS)

    @staticmethod
    def _strip_html(html: str) -> str:
        import re
        text = re.sub(r"<[^>]+>", " ", html)
        return re.sub(r"\s+", " ", text).strip()
