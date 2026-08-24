"""资讯 API：列表（分页/筛选）+ 详情（概念/逻辑图/可信度/来源链接）。"""
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Concept, News

router = APIRouter(prefix="/api/news", tags=["news"])


def _parse_json_list(text: str, default=None):
    try:
        v = json.loads(text or "[]")
        return v if isinstance(v, list) else (default or [])
    except Exception:
        return default or []


def _list_item(n: News) -> dict:
    names = _parse_json_list(n.source_names)
    urls = _parse_json_list(n.source_urls)
    return {
        "id": n.id,
        "title": n.title,
        "category": n.category,
        "summary": n.summary,
        "source_names": names,
        "source_links": [
            {"name": nm, "url": u} for nm, u in zip(names, urls)
        ],
        "multi_source": n.multi_source,
        "confidence": n.confidence,
        "published_at": n.published_at.isoformat() if n.published_at else None,
    }


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    """分类及计数（前端筛选 chips 用）。"""
    rows = db.query(News.category, func.count(News.id)).group_by(News.category).all()
    return {"categories": [{"name": c, "count": n} for c, n in rows if c]}


@router.get("")
def list_news(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: str | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(News)
    if category:
        q = q.filter(News.category == category)
    if keyword:
        like = f"%{keyword.strip()}%"
        q = q.filter((News.title.like(like)) | (News.summary.like(like)) | (News.body.like(like)))
    total = q.count()
    items = (
        q.order_by(News.published_at.desc(), News.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_list_item(n) for n in items],
    }


@router.get("/{news_id}")
def get_news(news_id: int, db: Session = Depends(get_db)):
    n = db.get(News, news_id)
    if not n:
        raise HTTPException(404, "资讯不存在")
    concepts = db.query(Concept).filter_by(news_id=n.id).all()
    names = _parse_json_list(n.source_names)
    urls = _parse_json_list(n.source_urls)
    return {
        "id": n.id,
        "title": n.title,
        "category": n.category,
        "summary": n.summary,
        "body": n.body,
        "diagram": n.diagram,
        "confidence": n.confidence,
        "quality_score": n.quality_score,
        "multi_source": n.multi_source,
        "source_links": [
            {"name": nm, "url": u} for nm, u in zip(names, urls)
        ],
        "concepts": [
            {
                "term": c.term,
                "en": c.en,
                "explanation": c.explanation,
                "analogy": c.analogy,
                "difficulty": c.difficulty,
            }
            for c in concepts
        ],
        "published_at": n.published_at.isoformat() if n.published_at else None,
    }
