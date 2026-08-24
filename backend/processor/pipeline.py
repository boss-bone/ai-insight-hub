"""处理流水线：原始数据 → 清洗 → 去重 → AI 整合 → 相关性过滤 → 入库 → 通知。"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from .. import database as db
from ..config import config
from ..llm import is_mock
from . import ai_processor
from .cleaner import clean_items
from .dedup import deduplicate

logger = logging.getLogger("aih.pipeline")


def run_pipeline(raw_groups: Dict[str, List[dict]]) -> Dict[str, int]:
    """执行完整处理流程。

    raw_groups: {source_id: [RawItem 字典列表]}
    返回统计信息 {collected, merged_groups, new_items, dropped}
    """
    proc_cfg = config.processor
    threshold = float(proc_cfg.get("dedup_threshold", 0.85))
    relevance_threshold = float(proc_cfg.get("relevance_threshold", 0.6))

    # 1. 清洗
    all_clean: List[dict] = []
    for sid, items in raw_groups.items():
        for it in items:
            d = it.__dict__ if hasattr(it, "__dict__") else dict(it)
            all_clean.append(d)
    all_clean = clean_items(all_clean)

    # 2. 去重（语义相似度 > threshold 合并）
    groups = deduplicate(all_clean, threshold)
    logger.info("清洗后 %d 条 → 去重后 %d 组", len(all_clean), len(groups))

    stats = {"collected": len(all_clean), "merged_groups": len(groups),
             "new_items": 0, "dropped": 0}

    for group in groups:
        # 3. 与库内已有条目比对（URL 维度）
        existing = None
        for it in group:
            existing = db.item_exists(it.get("url", ""))
            if existing:
                break

        # 4. AI 整合
        result = ai_processor.integrate_group(group, proc_cfg)
        if result is None:
            stats["dropped"] += 1
            continue

        # 5. 相关性过滤
        if not ai_processor.is_relevant(
            result["title"], result["summary"], relevance_threshold
        ):
            stats["dropped"] += 1
            continue

        source_ids = list({it.get("source_id") for it in group})
        source_names = list({it.get("source_name") for it in group})
        published = _group_published(group)
        terms = result.get("terms", [])

        if existing:
            # 多源合并更新
            db.update_item_merged(
                existing["id"], result["title"], result["summary"],
                result["content"], result["category"], terms,
                result["relevance_score"], source_ids, source_names,
            )
        else:
            db.insert_item({
                "title": result["title"],
                "summary": result["summary"],
                "content": result["content"],
                "category": result["category"],
                "url": group[0].get("url", ""),
                "source_ids": source_ids,
                "source_names": source_names,
                "published_at": published,
                "quality": result["relevance_score"],
                "terms": terms,
            })
            stats["new_items"] += 1

    if stats["new_items"] > 0:
        db.add_notification(
            f"发现 {stats['new_items']} 条新的 AI 资讯",
            stats["new_items"],
            len(raw_groups),
        )
    return stats


def _group_published(group: List[dict]) -> str:
    """取组内最早发布时间，缺省用当前时间。"""
    times = [it.get("published_at") for it in group if it.get("published_at")]
    if times:
        return min(times)
    return datetime.now(timezone.utc).isoformat()
