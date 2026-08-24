"""采集器注册表：根据配置创建对应的采集器实例。"""
from __future__ import annotations

from typing import Dict, List

from ..config import Config
from .base import BaseCollector
from .hackernews import HackerNewsCollector
from .producthunt import ProductHuntCollector
from .rss import RssCollector


def create_collector(source_cfg: dict) -> BaseCollector:
    stype = source_cfg.get("type", "rss")
    if stype == "api":
        if source_cfg["id"] == "hackernews":
            return HackerNewsCollector(source_cfg)
        if source_cfg["id"] == "producthunt":
            return ProductHuntCollector(source_cfg)
        raise ValueError(f"未知的 API 采集器: {source_cfg['id']}")
    return RssCollector(source_cfg)


def build_collectors(cfg: Config) -> List[BaseCollector]:
    collectors: List[BaseCollector] = []
    for source_cfg in cfg.enabled_sources():
        try:
            col = create_collector(source_cfg)
            if col.is_available():
                collectors.append(col)
            else:
                print(f"[collector] {source_cfg['id']} 需要 token，已跳过（配置后启用）")
        except Exception as e:  # noqa: BLE001
            print(f"[collector] {source_cfg['id']} 初始化失败: {e}")
    return collectors
