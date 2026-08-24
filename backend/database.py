"""SQLite 数据访问层。"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .config import config

_lock = threading.Lock()
_conn: Optional[sqlite3.Connection] = None


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        config.db_path.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(str(config.db_path), check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _init_schema(_conn)
    return _conn


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS sources (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            enabled INTEGER DEFAULT 1,
            last_fetch_at TEXT,
            last_status TEXT DEFAULT 'idle',
            fail_count INTEGER DEFAULT 0,
            last_error TEXT
        );

        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            summary TEXT,
            content TEXT,
            category TEXT DEFAULT '行业动态',
            url TEXT,
            source_ids TEXT,
            source_names TEXT,
            published_at TEXT,
            fetched_at TEXT,
            quality REAL DEFAULT 0.0,
            terms TEXT,
            created_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_items_published ON items(published_at DESC);
        CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            new_count INTEGER DEFAULT 0,
            source_count INTEGER DEFAULT 0,
            created_at TEXT,
            read INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS conversations (
            item_id INTEGER PRIMARY KEY,
            messages TEXT,
            updated_at TEXT
        );
        """
    )
    conn.commit()


# ---------------- 通用 ----------------
def execute(sql: str, params: tuple = ()) -> int:
    with _lock:
        conn = _get_conn()
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid


def query(sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
    conn = _get_conn()
    rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def query_one(sql: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
    rows = query(sql, params)
    return rows[0] if rows else None


# ---------------- 数据源状态 ----------------
def upsert_source_meta(source: Dict[str, Any]) -> None:
    conn = _get_conn()
    with _lock:
        conn.execute(
            """INSERT INTO sources (id, name, type, enabled)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 name=excluded.name, type=excluded.type, enabled=excluded.enabled""",
            (source["id"], source.get("name", source["id"]),
             source.get("type", "rss"), 1 if source.get("enabled", True) else 0),
        )
        conn.commit()


def get_source_meta(source_id: str) -> Optional[Dict[str, Any]]:
    return query_one("SELECT * FROM sources WHERE id=?", (source_id,))


def mark_source_ok(source_id: str) -> None:
    conn = _get_conn()
    with _lock:
        conn.execute(
            "UPDATE sources SET last_status='ok', fail_count=0, last_error=NULL, last_fetch_at=? WHERE id=?",
            (now_iso(), source_id),
        )
        conn.commit()


def mark_source_degraded(source_id: str, error: str) -> None:
    conn = _get_conn()
    with _lock:
        meta = get_source_meta(source_id)
        fail_count = (meta["fail_count"] if meta else 0) + 1
        conn.execute(
            "UPDATE sources SET last_status='degraded', fail_count=?, last_error=?, last_fetch_at=? WHERE id=?",
            (fail_count, error[:500], now_iso(), source_id),
        )
        conn.commit()


def degraded_sources() -> List[Dict[str, Any]]:
    return query(
        "SELECT * FROM sources WHERE last_status='degraded' AND fail_count >= 3"
    )


# ---------------- 资讯条目 ----------------
def item_exists(url: str) -> Optional[Dict[str, Any]]:
    if not url:
        return None
    return query_one("SELECT * FROM items WHERE url=?", (url,))


def insert_item(data: Dict[str, Any]) -> int:
    return execute(
        """INSERT INTO items
           (title, summary, content, category, url, source_ids, source_names,
            published_at, fetched_at, quality, terms, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data["title"], data.get("summary", ""), data.get("content", ""),
            data.get("category", "行业动态"), data.get("url", ""),
            json.dumps(data.get("source_ids", []), ensure_ascii=False),
            json.dumps(data.get("source_names", []), ensure_ascii=False),
            data.get("published_at") or now_iso(),
            now_iso(), data.get("quality", 0.0),
            json.dumps(data.get("terms", []), ensure_ascii=False),
            now_iso(),
        ),
    )


def update_item_merged(item_id: int, title: str, summary: str, content: str,
                       category: str, terms: list, quality: float,
                       extra_source_ids: List[str], extra_source_names: List[str]) -> None:
    conn = _get_conn()
    with _lock:
        row = conn.execute(
            "SELECT source_ids, source_names FROM items WHERE id=?",
            (item_id,),
        ).fetchone()
        ids = set(json.loads(row["source_ids"]))
        names = set(json.loads(row["source_names"]))
        ids.update(extra_source_ids)
        names.update(extra_source_names)
        conn.execute(
            """UPDATE items SET title=?, summary=?, content=?, category=?,
               terms=?, quality=?, source_ids=?, source_names=?, fetched_at=? WHERE id=?""",
            (title, summary, content, category,
             json.dumps(terms, ensure_ascii=False), quality,
             json.dumps(sorted(ids), ensure_ascii=False),
             json.dumps(sorted(names), ensure_ascii=False),
             now_iso(), item_id),
        )
        conn.commit()


def list_items(page: int = 1, page_size: int = 20, q: str = "",
               category: str = "", source: str = "") -> Dict[str, Any]:
    where = []
    params: list = []
    if q:
        where.append("(title LIKE ? OR summary LIKE ?)")
        params += [f"%{q}%", f"%{q}%"]
    if category:
        where.append("category=?")
        params.append(category)
    if source:
        where.append("source_ids LIKE ?")
        params.append(f"%\"{source}\"%")
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    total = query_one(f"SELECT COUNT(*) AS c FROM items {where_sql}", tuple(params))["c"]
    offset = (page - 1) * page_size
    rows = query(
        f"""SELECT id, title, summary, category, url, source_ids, source_names,
                   published_at, fetched_at, quality, terms
            FROM items {where_sql}
            ORDER BY published_at DESC LIMIT ? OFFSET ?""",
        tuple(params + [page_size, offset]),
    )
    for r in rows:
        r["source_ids"] = json.loads(r["source_ids"] or "[]")
        r["source_names"] = json.loads(r["source_names"] or "[]")
        r["terms"] = json.loads(r["terms"] or "[]")
        r["is_multi_source"] = len(r["source_ids"]) >= 2
    return {"total": total, "page": page, "page_size": page_size, "items": rows}


def get_item(item_id: int) -> Optional[Dict[str, Any]]:
    row = query_one("SELECT * FROM items WHERE id=?", (item_id,))
    if row:
        row["source_ids"] = json.loads(row["source_ids"] or "[]")
        row["source_names"] = json.loads(row["source_names"] or "[]")
        row["terms"] = json.loads(row["terms"] or "[]")
    return row


def categories() -> List[str]:
    rows = query("SELECT DISTINCT category FROM items ORDER BY category")
    return [r["category"] for r in rows]


def source_summary() -> List[Dict[str, Any]]:
    return query(
        "SELECT source_ids, COUNT(*) AS c FROM items GROUP BY source_ids ORDER BY c DESC"
    )


def recent_count(hours: float = 12) -> int:
    from datetime import datetime, timedelta, timezone
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    return query_one(
        "SELECT COUNT(*) AS c FROM items WHERE fetched_at >= ?", (since,)
    )["c"]


# ---------------- 通知 ----------------
def add_notification(message: str, new_count: int, source_count: int) -> int:
    return execute(
        "INSERT INTO notifications (message, new_count, source_count, created_at) VALUES (?, ?, ?, ?)",
        (message, new_count, source_count, now_iso()),
    )


def latest_notification() -> Optional[Dict[str, Any]]:
    return query_one("SELECT * FROM notifications ORDER BY id DESC LIMIT 1")


def mark_notifications_read() -> None:
    execute("UPDATE notifications SET read=1")


# ---------------- 会话（Agent 问答） ----------------
def save_conversation(item_id: int, messages: List[Dict[str, str]]) -> None:
    execute(
        """INSERT INTO conversations (item_id, messages, updated_at)
           VALUES (?, ?, ?)
           ON CONFLICT(item_id) DO UPDATE SET messages=excluded.messages, updated_at=excluded.updated_at""",
        (item_id, json.dumps(messages, ensure_ascii=False), now_iso()),
    )


def get_conversation(item_id: int) -> List[Dict[str, str]]:
    row = query_one("SELECT messages FROM conversations WHERE item_id=?", (item_id,))
    return json.loads(row["messages"]) if row else []
