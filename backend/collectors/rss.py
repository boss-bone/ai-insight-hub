"""通用 RSS 采集器：适配 arXiv / TechCrunch / 机器之心 / 量子位 / The Verge / VentureBeat 等。"""
from __future__ import annotations

import asyncio
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import List

import feedparser
import httpx

from ..config import config
from .base import BaseCollector, RawItem

# RSS 源 -> 内容字段优先级
FIELD_PRIORITY = ["summary", "description", "content"]


class RssCollector(BaseCollector):
    source_type = "rss"

    async def fetch(self) -> List[RawItem]:
        endpoint = self.cfg["endpoint"]
        headers = config.collector.get("http_headers", {})
        timeout = config.collector.get("request_timeout", 15)
        max_items = int(self.cfg.get("max_items", config.collector.get("max_items_per_source", 20)))

        # 同步 feedparser 放进线程池避免阻塞事件循环
        def _parse() -> feedparser.FeedParserDict:
            with httpx.Client(headers=headers, timeout=timeout, follow_redirects=True) as client:
                resp = client.get(endpoint)
                resp.raise_for_status()
                return feedparser.parse(resp.content)

        feed = await asyncio.to_thread(_parse)
        if feed.bozo and not feed.entries:
            raise RuntimeError(f"RSS 解析失败: {feed.bozo_exception}")

        items: List[RawItem] = []
        for entry in feed.entries[:max_items]:
            title = (entry.get("title") or "").strip()
            url = (entry.get("link") or "").strip()
            if not title or not url:
                continue

            summary = self._extract_text(entry)
            published = self._parse_time(entry)

            items.append(RawItem(
                source_id=self.source_id,
                source_name=self.source_name,
                title=title,
                url=url,
                summary=summary,
                published_at=published,
            ))
        return items

    @staticmethod
    def _extract_text(entry) -> str:
        text = ""
        for key in FIELD_PRIORITY:
            val = entry.get(key)
            if val:
                text = val if isinstance(val, str) else str(val)
                break
        # feedparser 的 content 是列表
        if entry.get("content") and isinstance(entry["content"], list):
            text = entry["content"][0].get("value", text)
        return RssCollector._strip_html(text)

    @staticmethod
    def _strip_html(html: str) -> str:
        import re
        text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", html)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:800]

    @staticmethod
    def _parse_time(entry) -> str:
        for key in ("published", "updated", "created"):
            raw = entry.get(key)
            if not raw:
                continue
            try:
                dt = parsedate_to_datetime(raw)
                return dt.astimezone().isoformat()
            except Exception:  # noqa: BLE001
                continue
        return datetime.now().astimezone().isoformat()
