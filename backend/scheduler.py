"""定时采集调度器（asyncio 循环，频率可配置）。

规则：
- 周期性：每 frequency_hours 小时采集一次（默认 12h）
- 启动时：若 collect_on_start=true 且库内无数据，立即采集
- 降级：某源连续 3 次失败标记 degraded（见 database.degraded_sources）
"""
from __future__ import annotations

import asyncio
import logging
from typing import Dict, List

from . import database as db
from .collectors import build_collectors
from .collectors.base import RawItem
from .config import config
from .processor import pipeline

logger = logging.getLogger("aih.scheduler")

_is_running = False


async def collect_once(manual: bool = False) -> Dict[str, int]:
    """执行一次采集+处理全流程。"""
    collectors = build_collectors(config)
    if not collectors:
        logger.warning("没有可用的采集器，请检查 config.json")
        return {"collected": 0, "merged_groups": 0, "new_items": 0, "dropped": 0}

    raw_groups: Dict[str, List[RawItem]] = {}
    for col in collectors:
        try:
            db.upsert_source_meta({
                "id": col.source_id, "name": col.source_name,
                "type": col.source_type, "enabled": True,
            })
            items = await col.fetch()
            raw_groups[col.source_id] = items
            db.mark_source_ok(col.source_id)
            logger.info("[%s] 采集 %d 条", col.source_id, len(items))
        except Exception as e:  # noqa: BLE001
            db.mark_source_degraded(col.source_id, str(e))
            logger.warning("[%s] 采集失败: %s", col.source_id, e)

    stats = pipeline.run_pipeline(raw_groups)
    logger.info("采集完成: %s", stats)
    return stats


async def _loop() -> None:
    global _is_running
    freq = float(config.collector.get("frequency_hours", 12))
    interval = freq * 3600
    logger.info("采集调度启动，频率: %.1f 小时", freq)

    # 启动即采集（若开启且库为空）
    if config.collector.get("collect_on_start", True):
        count = db.query_one("SELECT COUNT(*) AS c FROM items")["c"]
        if count == 0:
            try:
                await collect_once()
            except Exception as e:  # noqa: BLE001
                logger.error("启动采集失败: %s", e)

    while _is_running:
        await asyncio.sleep(interval)
        try:
            await collect_once()
        except Exception as e:  # noqa: BLE001
            logger.error("定时采集失败: %s", e)


def start_scheduler() -> None:
    global _is_running
    if not config.collector.get("enabled", True):
        logger.info("采集已禁用（collector.enabled=false）")
        return
    _is_running = True
    asyncio.get_event_loop().create_task(_loop())


def stop_scheduler() -> None:
    global _is_running
    _is_running = False
