"""采集模块 — 并发抓取 RSS 源，AI 关键词过滤，写入 RawItem"""
import asyncio
import calendar
import html
import io
import logging
import re
from datetime import datetime
from typing import Any

import feedparser
import httpx
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.config import load_config
from app.models import RawItem, Source

logger = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (compatible; AIInsightHub/1.0; +https://github.com/ai-insight-hub)"


def _parse_datetime(entry: dict) -> datetime | None:
    """从 feedparser entry 提取发布时间"""
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        t = entry.get(key)
        if t:
            try:
                return datetime.fromtimestamp(calendar.timegm(t))
            except Exception:
                continue
    return None


def _extract_text(entry: dict) -> str:
    """提取条目正文并清洗为纯文本"""
    content = entry.get("summary", "") or ""
    if not content and entry.get("content"):
        content = entry["content"][0].get("value", "") if entry["content"] else ""
    text = re.sub(r"<[^>]+>", " ", content)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def _extract_pdf_title(text: str) -> str:
    """从 PDF 首页提取标题：取首个 5 字以上、且不含明显页码/目录标记的行"""
    for line in text.splitlines():
        line = line.strip()
        if len(line) >= 5 and not re.match(r"^(page|p\.?\s*\d+|第\s*\d+\s*页|www\.|http)", line, re.I):
            return line[:120]
    return "AI Engineer 行业报告"


async def _fetch_pdf(client: httpx.AsyncClient, source: dict, cfg: dict) -> list[dict]:
    """下载 PDF 并提取文本，生成单条 RawItem（报告型内容）"""
    url = source.get("url", "")
    fetch_timeout = cfg["collection"].get("fetch_timeout", 20)
    max_chars = source.get("max_chars", 20000)
    keywords = [k.lower() for k in cfg["collection"].get("ai_keywords", [])]

    timeout = httpx.Timeout(connect=10, read=fetch_timeout, write=10, pool=5)
    resp = await client.get(
        url,
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT, "Accept": "application/pdf, */*"},
    )
    resp.raise_for_status()
    reader = PdfReader(io.BytesIO(resp.content))
    full_text = "\n".join((p.extract_text() or "") for p in reader.pages)
    full_text = re.sub(r"\n{3,}", "\n\n", full_text).strip()
    if not full_text:
        raise ValueError("PDF 未提取到文本（可能为扫描件，暂不支持 OCR）")

    title = _extract_pdf_title(full_text)
    content = full_text[:max_chars]
    if not any(k in (title + " " + content).lower() for k in keywords):
        return []
    return [{
        "source_id": source["id"],
        "title": title,
        "url": url,
        "content": content,
        "published": datetime.utcnow(),  # PDF 无发布时间字段，用抓取时刻
    }]


async def fetch_source(client: httpx.AsyncClient, cfg: dict, source: dict) -> tuple[dict, list[dict]]:
    """抓取单个源，返回 (状态, items)

    按 source["type"] 分流：
      - rss:  feedparser 解析，逐条关键词过滤 + since 时间窗
      - pdf:  下载 PDF → pypdf 提取文本 → 单条报告内容
    注意：httpx 的 connect 超时不覆盖 DNS 解析耗时，需用 asyncio.wait_for 做总超时兜底，
    防止不可达域名把整个采集管道挂起。
    """
    stype = source.get("type", "rss")
    url = source.get("url", "")
    fetch_timeout = cfg["collection"].get("fetch_timeout", 20)
    max_items = cfg["collection"].get("max_items_per_source", 30)
    keywords = [k.lower() for k in cfg["collection"].get("ai_keywords", [])]
    since_raw = cfg["collection"].get("since", "")
    since = datetime.fromisoformat(since_raw) if since_raw else None  # 只保留该日期之后发布的条目

    async def _do_fetch():
        # 结构化超时：connect 5s / read fetch_timeout
        timeout = httpx.Timeout(connect=5, read=fetch_timeout, write=10, pool=5)
        resp = await client.get(
            url,
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, text/xml, */*"},
        )
        resp.raise_for_status()
        return resp

    try:
        if stype == "pdf":
            items = await asyncio.wait_for(_fetch_pdf(client, source, cfg), timeout=fetch_timeout + 20)
            return {"ok": True, "error": "", "count": len(items)}, items

        resp = await asyncio.wait_for(_do_fetch(), timeout=fetch_timeout + 8)
        feed = feedparser.parse(resp.content)
        items: list[dict] = []
        for entry in feed.entries[:max_items]:
            title = (entry.get("title") or "").strip()
            link = (entry.get("link") or "").strip()
            if not title or not link:
                continue
            text = (title + " " + _extract_text(entry)).lower()
            # AI 关键词过滤：标题或摘要命中任一关键词才保留
            if not any(k in text for k in keywords):
                continue
            published = _parse_datetime(entry)
            if since and published and published < since:
                continue  # 早于 since 的旧条目不采集（省 token）
            items.append({
                "source_id": source["id"],
                "title": title,
                "url": link,
                "content": _extract_text(entry)[:4000],
                "published": published,
            })
        return {"ok": True, "error": "", "count": len(items)}, items
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:200], "count": 0}, []


async def collect(session: Session, job_id: str = "", sources: list[dict] | None = None) -> dict:
    """并发采集源（默认所有启用源，可传入子集），写 RawItem 与 Source 状态，返回统计"""
    cfg = load_config()
    if sources is None:
        sources = [s for s in cfg["sources"] if s.get("enabled", True)]
    concurrency = cfg["collection"].get("concurrency", 5)
    semaphore = asyncio.Semaphore(concurrency)

    async def _one(client: httpx.AsyncClient, source: dict):
        async with semaphore:
            return await fetch_source(client, cfg, source)

    stats: dict = {
        "total_sources": len(sources),
        "ok_sources": 0,
        "fail_sources": 0,
        "raw_items": 0,
        "source_status": {},
    }

    async with httpx.AsyncClient() as client:
        seen_urls: set[str] = set()  # 会话内已加入的 URL（同一轮多源重复）
        for i in range(0, len(sources), concurrency):
            batch = sources[i:i + concurrency]
            results = await asyncio.gather(*[_one(client, s) for s in batch])
            for source, (status, items) in zip(batch, results):
                stats["source_status"][source["id"]] = {
                    "ok": status["ok"], "count": status["count"], "error": status["error"],
                }
                if status["ok"]:
                    stats["ok_sources"] += 1
                else:
                    stats["fail_sources"] += 1
                _upsert_source(session, source, status)
                if status["ok"]:
                    for it in items:
                        if it["url"] in seen_urls:
                            continue  # 本轮已收录
                        if session.query(RawItem.id).filter(RawItem.url == it["url"]).first():
                            continue  # 历史已收录
                        seen_urls.add(it["url"])
                        session.add(RawItem(
                            job_id=job_id,
                            source_id=it["source_id"],
                            title=it["title"],
                            url=it["url"],
                            content=it["content"],
                            fetched_at=datetime.utcnow(),
                        ))
                        stats["raw_items"] += 1
    session.commit()
    return stats


def _upsert_source(session: Session, source_cfg: dict, status: dict):
    s = session.get(Source, source_cfg["id"])
    if s is None:
        s = Source(
            id=source_cfg["id"],
            name=source_cfg.get("name", source_cfg["id"]),
            type=source_cfg.get("type", "rss"),
            url=source_cfg.get("url", ""),
            category=source_cfg.get("category", "media"),
            enabled=source_cfg.get("enabled", True),
        )
        session.add(s)
    s.last_fetch = datetime.utcnow()
    s.fetch_ok = status["ok"]
    s.fail_count = 0 if status["ok"] else (s.fail_count or 0) + 1
