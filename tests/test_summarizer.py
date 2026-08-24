"""摘要/整合模块测试 — 降级提取与 overview 入库"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal  # noqa: E402
from app.services import summarizer  # noqa: E402


def _group():
    return [{
        "source_id": "arxiv_ro",
        "title": "Diffusion Policy 2.0 paper released",
        "url": "https://arxiv.org/abs/xxxx",
        "published": datetime.utcnow(),
        "content": "A new paper proposes Diffusion Policy 2.0 for robot manipulation with action chunking.",
    }]


def test_fallback_creates_news():
    db = SessionLocal()
    try:
        news = summarizer.create_news_fallback(db, _group())
        assert news.title
        assert news.status == "published"
        assert "本地提取" in news.body or "降级" in news.body
    finally:
        db.close()


def test_parse_json_handles_code_fence():
    raw = '```json\n{"title": "abc"}\n```'
    assert summarizer._parse_json(raw) == {"title": "abc"}


def test_parse_json_handles_plain():
    assert summarizer._parse_json('{"a": 1}') == {"a": 1}


def test_parse_json_invalid_returns_none():
    assert summarizer._parse_json("not json at all") is None


def test_build_body_html_sections():
    data = {
        "sections": {
            "overview": "概述内容",
            "key_points": ["k1", "k2"],
            "deep_dive": {"concept": "MoE", "content": "展开内容"},
            "impact": {"users": "u", "pm": "p", "industry": "i"},
            "risks": ["r1"],
        }
    }
    html = summarizer._build_body_html(data)
    assert "概述内容" in html
    assert "k1" in html
    assert "展开讲解" in html
    assert "风险与局限" in html


def test_overview_creates_concepts_and_diagram():
    db = SessionLocal()
    try:
        data = {
            "title": "测试 overview 入库",
            "category": "论文前沿",
            "summary": "摘要",
            "sections": {"overview": "概述", "key_points": [], "risks": []},
            "diagram": {"title": "图", "steps": [["a", "A"], ["b", "B"]]},
            "terms": [{"term": "扩散模型", "en": "Diffusion", "explanation": "解释",
                       "analogy": "类比", "difficulty": "hard"}],
            "confidence": {"multi_source": False, "notes": "单源"},
        }
        news = summarizer.create_news_from_overview(db, _group(), data)
        assert news.title == "测试 overview 入库"
        assert news.category == "论文前沿"
        assert news.diagram and '"steps"' in news.diagram
        assert len(news.concepts) == 1
        assert news.concepts[0].term == "扩散模型"
        assert news.multi_source is False
    finally:
        db.close()
