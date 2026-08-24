"""采集服务：rss/pdf 分流、AI 关键词过滤、时间窗过滤、写 RawItem。

设计：
- 并发抓取用线程池（纯网络，不碰 DB）→ 主线程统一入库（URL 精确去重）
- 单源失败不影响整体（返回 error 统计），httpx timeout + 线程超时兜底
- URL 唯一约束冲突：会话内 seen_urls + 库内已存在 URL 双重去重
"""
import concurrent.futures
import re
from datetime import datetime, timedelta
from io import BytesIO

import feedparser
import httpx
from pypdf import PdfReader

from app.models import RawItem

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 AI-Insight-Hub/1.0")
_HTTP_TIMEOUT = 15.0
_PDF_TIMEOUT = 40.0
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


# ---------------- 工具 ----------------
def strip_html(text: str) -> str:
    if not text:
        return ""
    return _WS_RE.sub(" ", _TAG_RE.sub(" ", text)).strip()


def parse_datetime(struct_time):
    """feedparser 的 published_parsed 是 UTC struct_time → naive UTC datetime。"""
    if not struct_time:
        return None
    try:
        return datetime(*struct_time[:6])
    except Exception:
        return None


def parse_since(since_str: str) -> datetime | None:
    """'2026-08-01' → naive UTC 当日零点。"""
    if not since_str:
        return None
    try:
        return datetime.fromisoformat(since_str.strip())
    except Exception:
        return None


def keyword_hit(text: str, keywords: list[str]) -> bool:
    if not keywords:
        return True
    t = text.lower()
    return any(kw.lower() in t for kw in keywords if kw)


# ---------------- 单源抓取 ----------------
def _fetch_rss(source: dict, since_dt, max_items: int, keywords: list[str]):
    with httpx.Client(timeout=_HTTP_TIMEOUT, headers={"User-Agent": _UA},
                      follow_redirects=True) as client:
        resp = client.get(source["url"])
        resp.raise_for_status()
    feed = feedparser.parse(resp.content)
    items = []
    for entry in feed.entries[: max_items * 4]:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()
        if not link:
            continue
        summary = strip_html(
            entry.get("summary") or entry.get("description") or entry.get("content", [{}])[0].get("value", "")
        )
        if keywords and not keyword_hit(title + " " + summary, keywords):
            continue
        pub = parse_datetime(entry.get("published_parsed") or entry.get("updated_parsed"))
        if since_dt and pub and pub < since_dt:
            continue
        items.append({"title": title, "url": link, "content": summary, "published": pub})
        if len(items) >= max_items:
            break
    return items


def _fetch_pdf(source: dict, since_dt, max_items: int):
    with httpx.Client(timeout=_PDF_TIMEOUT, headers={"User-Agent": _UA},
                      follow_redirects=True) as client:
        resp = client.get(source["url"])
        resp.raise_for_status()
    reader = PdfReader(BytesIO(resp.content))
    pages = []
    for page in reader.pages[:20]:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    text = strip_html(" ".join(pages))
    title = source.get("name", "PDF 报告")
    if reader.metadata and getattr(reader.metadata, "title", None):
        title = reader.metadata.title.strip()
    return [{"title": title, "url": source["url"], "content": text[:3000], "published": None}]


def _fetch_source(source: dict, since_dt, max_items: int, keywords: list[str]):
    """返回 (items, error)。单源异常不抛出。"""
    try:
        if source.get("type") == "pdf":
            items = _fetch_pdf(source, since_dt, max_items)
        else:
            items = _fetch_rss(source, since_dt, max_items, keywords)
        return items, None
    except Exception as e:  # 网络/解析异常均容忍
        return [], f"{type(e).__name__}: {e}"


# ---------------- 主入口 ----------------
def collect(session, job_id: str, since: str | None = None,
            max_items: int | None = None, concurrency: int | None = None,
            keywords: list[str] | None = None, sources: list[dict] | None = None,
            only_source_ids: list[str] | None = None) -> dict:
    """采集全部（或指定）enabled 源 → 入库 RawItem。返回 {source_id: 统计}。"""
    from app.config import settings

    since_dt = parse_since(since if since is not None else settings.since)
    max_items = max_items or settings.max_items_per_source
    concurrency = concurrency or settings.concurrency
    keywords = keywords if keywords is not None else settings.ai_keywords

    srcs = [s for s in (sources if sources is not None else settings.enabled_sources())]
    if only_source_ids:
        srcs = [s for s in srcs if s["id"] in only_source_ids]

    # Phase 1：并发抓取（纯网络，线程安全）
    fetched: dict[str, list] = {}
    results: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = {
            ex.submit(_fetch_source, s, since_dt, max_items, keywords): s["id"]
            for s in srcs
        }
        for fut in concurrent.futures.as_completed(futures):
            sid = futures[fut]
            try:
                items, err = fut.result()
            except Exception as e:
                items, err = [], f"{type(e).__name__}: {e}"
            fetched[sid] = items
            results[sid] = {"fetched": len(items), "kept": 0, "error": err}

    # Phase 2：主线程入库（库内 URL 去重 + 会话内去重）
    existing = {row[0] for row in session.query(RawItem.url).all()}
    seen: set[str] = set()
    for sid, items in fetched.items():
        kept = 0
        for it in items:
            if it["url"] in seen or it["url"] in existing:
                continue
            seen.add(it["url"])
            session.add(RawItem(
                job_id=job_id,
                source_id=sid,
                title=it["title"],
                url=it["url"],
                content=it["content"][:4000],
                published=it.get("published"),
            ))
            kept += 1
        results[sid]["kept"] = kept
    session.commit()
    return results
