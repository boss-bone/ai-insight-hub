"""采集器抽象基类：定义统一的采集接口与原始条目结构。"""
from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class RawItem:
    """采集到的原始条目（未经处理）。"""
    source_id: str
    source_name: str
    title: str
    url: str
    summary: str = ""
    content: str = ""
    published_at: str = ""          # ISO 格式，尽量填充
    extra: Dict[str, Any] = field(default_factory=dict)


class BaseCollector(abc.ABC):
    source_id: str = ""
    source_name: str = ""
    source_type: str = "rss"        # rss | api

    def __init__(self, source_cfg: Dict[str, Any]):
        self.cfg = source_cfg
        self.source_id = source_cfg["id"]
        self.source_name = source_cfg.get("name", self.source_id)
        self.source_type = source_cfg.get("type", "rss")

    @abc.abstractmethod
    async def fetch(self) -> List[RawItem]:
        """抓取原始条目列表。失败时抛出异常由调度器捕获并标记降级。"""

    def is_available(self) -> bool:
        """源是否可用（如需要 token 但未提供时返回 False）。"""
        if self.cfg.get("needs_token") and not self.cfg.get("token"):
            return False
        return True

    def build_url(self, url: str) -> str:
        return url.strip()
