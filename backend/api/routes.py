"""REST API 路由。"""
from __future__ import annotations

import asyncio
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from .. import database as db
from ..config import config
from ..llm import is_mock
from ..processor import ai_processor
from ..scheduler import collect_once

router = APIRouter(prefix="/api")


@router.get("/health")
async def health() -> Dict[str, object]:
    return {
        "status": "ok",
        "site": config.site.get("name"),
        "llm_mode": "mock" if is_mock() else "deepseek",
        "mock_hint": "未配置 DEEPSEEK_API_KEY，当前为离线模拟模式" if is_mock() else None,
    }


@router.get("/meta")
async def meta() -> Dict[str, object]:
    """站内通知 + 更新状态 + 筛选元数据。"""
    notif = db.latest_notification()
    sources = db.query(
        "SELECT * FROM sources ORDER BY last_fetch_at DESC"
    )
    total = db.query_one("SELECT COUNT(*) AS c FROM items")["c"]
    return {
        "site": config.site,
        "notification": notif,
        "sources_status": sources,
        "total_items": total,
        "categories": db.categories(),
        "llm_mode": "mock" if is_mock() else "deepseek",
    }


@router.get("/items")
async def list_items(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str = "",
    category: str = "",
    source: str = "",
) -> Dict[str, object]:
    return db.list_items(page, page_size, q.strip(), category.strip(), source.strip())


@router.get("/items/{item_id}")
async def get_item(item_id: int) -> Dict[str, object]:
    item = db.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="资讯不存在")
    # 附带最近的会话历史，便于前端恢复上下文
    item["conversation"] = db.get_conversation(item_id)
    return item


@router.post("/items/{item_id}/ask")
async def ask(
    item_id: int,
    body: Dict[str, object],
) -> Dict[str, object]:
    item = db.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="资讯不存在")

    question = str(body.get("question", "")).strip()
    if not question:
        raise HTTPException(status_code=422, detail="问题不能为空")

    history = [{"role": str(m["role"]), "content": str(m["content"])}
               for m in (body.get("history") or []) if isinstance(m, dict)]

    answer = ai_processor.ask_question(
        item["title"], item["content"], question, history
    )

    # 保存会话（含用户问题与回答）
    new_history = history + [
        {"role": "user", "content": question},
        answer,
    ]
    db.save_conversation(item_id, new_history[-20:])
    return {"answer": answer["content"], "conversation": new_history}


@router.post("/admin/collect")
async def trigger_collect() -> Dict[str, object]:
    """手动触发一次采集（本地/运维使用）。"""
    try:
        stats = await asyncio.wait_for(collect_once(manual=True), timeout=300)
        return {"ok": True, "stats": stats}
    except asyncio.TimeoutError:
        return {"ok": False, "error": "采集超时（>5min）"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


@router.post("/notifications/read")
async def mark_read() -> Dict[str, object]:
    db.mark_notifications_read()
    return {"ok": True}
