"""资讯 API — 列表 / 详情 / 元信息"""
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import load_config
from app.database import get_db
from app.models import News, Source, UpdateLog

router = APIRouter(prefix="/api", tags=["news"])


@router.get("/meta")
def meta(session: Session = Depends(get_db)):
    """站点元信息：来源数、分类计数、最近更新时间"""
    cfg = load_config()
    enabled_sources = len([s for s in cfg["sources"] if s.get("enabled", True)])
    ok_sources = session.query(Source).filter(Source.fetch_ok.is_(True)).count()
    categories = dict(
        session.query(News.category, func.count(News.id))
        .filter(News.status == "published")
        .group_by(News.category).all()
    )
    last_job = session.query(UpdateLog).filter(UpdateLog.status == "done") \
        .order_by(UpdateLog.finished_at.desc()).first()
    total = session.query(func.count(News.id)).filter(News.status == "published").scalar() or 0
    return {
        "name": cfg["app"]["name"],
        "total_news": total,
        "categories": categories,
        "sources": {"enabled": enabled_sources, "ok": ok_sources},
        "last_update": last_job.finished_at.isoformat() if last_job and last_job.finished_at else None,
        "schedule_cron": cfg["schedule"]["cron"],
    }


@router.get("/news")
def list_news(
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1, le=100),
    category: str = "",
    q: str = "",
    hot: bool = False,
    session: Session = Depends(get_db),
):
    cfg = load_config()
    page_size = page_size or cfg["app"].get("page_size", 20)

    query = session.query(News).filter(News.status == "published")
    if category and category != "全部":
        query = query.filter(News.category == category)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(News.title.like(like), News.summary.like(like)))
    if hot:
        query = query.filter(News.hot.is_(True))

    total = query.count()
    items = query.order_by(News.published_at.desc()) \
        .offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_brief(n) for n in items],
    }


@router.get("/news/{news_id}")
def get_news(news_id: int, session: Session = Depends(get_db)):
    n = session.get(News, news_id)
    if not n or n.status != "published":
        raise HTTPException(404, "资讯不存在或已下线")
    try:
        diagram = json.loads(n.diagram or "{}")
    except json.JSONDecodeError:
        diagram = {}
    try:
        confidence = json.loads(n.confidence or "{}")
    except json.JSONDecodeError:
        confidence = {}
    return {
        "id": n.id,
        "title": n.title,
        "category": n.category,
        "summary": n.summary,
        "body": n.body,
        "diagram": diagram,
        "confidence": confidence,
        "terms": [
            {"term": c.term, "en": c.en, "explanation": c.explanation,
             "analogy": c.analogy, "difficulty": c.difficulty}
            for c in n.concepts
        ],
        "source_names": json.loads(n.source_names or "[]"),
        "source_links": _source_links(n),
        "multi_source": n.multi_source,
        "hot": n.hot,
        "quality_score": n.quality_score,
        "published_at": _iso(n.published_at),
        "updated_at": _iso(n.updated_at),
    }


def _brief(n: News) -> dict:
    return {
        "id": n.id,
        "title": n.title,
        "category": n.category,
        "summary": n.summary,
        "source_names": json.loads(n.source_names or "[]"),
        "source_links": _source_links(n),
        "multi_source": n.multi_source,
        "hot": n.hot,
        "quality_score": n.quality_score,
        "published_at": _iso(n.published_at),
    }


def _source_links(n: News) -> list[dict]:
    """来源链接列表：[{name, url}]，与 source_names 索引对齐；无 URL 时 url 为空串"""
    names = json.loads(n.source_names or "[]")
    urls = json.loads(n.source_urls or "[]")
    pad = len(names) - len(urls)
    if pad > 0:
        urls = urls + [""] * pad
    return [{"name": names[i] if i < len(names) else "", "url": urls[i] or ""}
            for i in range(max(len(names), len(urls)))]


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None
