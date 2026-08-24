"""AI 整合服务：调 DeepSeek 生成 overview JSON → 建 News+Concepts；失败降级本地规则。

离线调用（summarize_group_offline）不碰 DB，可在线程池并发执行；
主线程用 materialize / fallback_news 统一入库，避免跨线程 session 竞态。
"""
import json
from datetime import datetime
from pathlib import Path

from app.models import Concept, News

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "ai" / "prompts"

VALID_CATEGORIES = ["论文前沿", "行业动态", "产品动态", "机器人具身智能", "模型发布", "开源项目"]

# 源分类 → 默认资讯分类（LLM 未给/给了非法值时兜底）
SOURCE_CATEGORY_MAP = {
    "official": "模型发布",
    "paper": "论文前沿",
    "media": "行业动态",
    "chinese": "行业动态",
    "robotics": "机器人具身智能",
    "report": "行业动态",
}

_DIFFICULTIES = ("easy", "medium", "hard")


def load_prompt(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def source_category(source_id: str) -> str:
    from app.config import settings
    s = settings.get_source(source_id)
    return SOURCE_CATEGORY_MAP.get((s or {}).get("category", ""), "行业动态")


def _norm_concept(c: dict) -> dict:
    d = c if isinstance(c, dict) else {}
    diff = (d.get("difficulty") or "medium").lower()
    return {
        "term": str(d.get("term") or "")[:200],
        "en": str(d.get("en") or "")[:200],
        "explanation": str(d.get("explanation") or ""),
        "analogy": str(d.get("analogy") or ""),
        "difficulty": diff if diff in _DIFFICULTIES else "medium",
    }


def _normalize_overview(ov: dict, entries: list[dict]) -> dict:
    cat = str(ov.get("category") or "").strip()
    if cat not in VALID_CATEGORIES:
        # entries 已携带按源分类映射好的中文类别，直接取用
        cats = [e.get("source_category") for e in entries if e.get("source_category")]
        cat = cats[0] if cats else "行业动态"
    concepts = [_norm_concept(c) for c in (ov.get("concepts") or [])]
    concepts = [c for c in concepts if c["term"]][:8]
    return {
        "title": str(ov.get("title") or "").strip()[:200],
        "category": cat,
        "summary": str(ov.get("summary") or "").strip(),
        "body": str(ov.get("body") or "").strip(),
        "diagram": str(ov.get("diagram") or "").strip(),
        "confidence": _clamp_float(ov.get("confidence"), 0.0, 1.0, 0.7),
        "quality_score": _clamp_float(ov.get("quality_score"), 0.0, 1.0, 0.7),
        "concepts": concepts,
    }


def _clamp_float(v, lo, hi, default):
    try:
        f = float(v)
        return max(lo, min(hi, f))
    except (TypeError, ValueError):
        return default


def _group_entries(group) -> list[dict]:
    return [
        {
            "title": it.title,
            "url": it.url,
            "content": (it.content or "")[:800],
            "source_category": SOURCE_CATEGORY_MAP.get(_src_cat(it.source_id), ""),
        }
        for it in group
    ]


def _src_cat(source_id: str) -> str:
    from app.config import settings
    s = settings.get_source(source_id)
    return (s or {}).get("category", "")


# ---------------- 离线调用 ----------------
def summarize_group_offline(provider, group, job_id: str = "") -> dict | None:
    """并发安全：只做 LLM 调用 + 结构归一化，不写库。失败返回 None。"""
    entries = _group_entries(group)
    if not entries:
        return None
    try:
        ov = provider.chat_json([
            {"role": "system", "content": load_prompt("overview")},
            {"role": "user", "content": json.dumps(entries, ensure_ascii=False)},
        ], temperature=0.3)
        if not isinstance(ov, dict) or not (ov.get("title") or "").strip():
            return None
        return _normalize_overview(ov, entries)
    except Exception:
        return None


# ---------------- 入库 ----------------
def materialize(session, group, ov: dict, job_id: str = "") -> News:
    """按 overview 建 News + Concepts。group 内第一条的非空 published 作为发布时间。"""
    source_ids = list(dict.fromkeys(it.source_id for it in group))
    source_names = [_name_of(sid) for sid in source_ids]
    source_urls = list(dict.fromkeys(it.url for it in group))
    pub = next((it.published for it in group if it.published), None)

    news = News(
        title=ov["title"],
        category=ov["category"],
        summary=ov["summary"],
        body=ov["body"],
        diagram=ov["diagram"],
        confidence=ov["confidence"],
        source_ids=json.dumps(source_ids, ensure_ascii=False),
        source_names=json.dumps(source_names, ensure_ascii=False),
        source_urls=json.dumps(source_urls, ensure_ascii=False),
        multi_source=len(source_urls) > 1,
        quality_score=ov["quality_score"],
        published_at=pub or datetime.utcnow(),
    )
    session.add(news)
    session.flush()
    for c in ov["concepts"]:
        session.add(Concept(
            news_id=news.id,
            term=c["term"],
            en=c["en"],
            explanation=c["explanation"],
            analogy=c["analogy"],
            difficulty=c["difficulty"],
        ))
    return news


def fallback_news(session, group, job_id: str = "") -> News:
    """降级：本地规则建 News（英文原文不翻译，标记低可信）。"""
    first = group[0]
    pub = next((it.published for it in group if it.published), None)
    content = (first.content or "").strip()
    news = News(
        title=(first.title or "未命名资讯")[:200],
        category=source_category(first.source_id),
        summary=content[:200],
        body=content[:2000] or "（原文内容为空）",
        diagram="",
        confidence=0.4,
        source_ids=json.dumps([first.source_id], ensure_ascii=False),
        source_names=json.dumps([_name_of(first.source_id)], ensure_ascii=False),
        source_urls=json.dumps([first.url], ensure_ascii=False),
        multi_source=len(group) > 1,
        quality_score=0.3,
        published_at=pub or datetime.utcnow(),
    )
    session.add(news)
    return news


def _name_of(source_id: str) -> str:
    from app.config import settings
    s = settings.get_source(source_id)
    return (s or {}).get("name", source_id)
