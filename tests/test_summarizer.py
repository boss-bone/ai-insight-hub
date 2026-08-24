"""整合服务单测（6 用例）：overview 归一化 / 离线调用 / 入库 / 降级。"""
from datetime import datetime

from app.database import init_db
from app.models import Concept, News, RawItem
from app.services.summarizer import (fallback_news, materialize,
                                     summarize_group_offline)

from fake_provider import FakeProvider


def _raw(title="OpenAI launches model", url="https://a/1", source_id="hn_ai"):
    return RawItem(job_id="j", source_id=source_id, title=title, url=url,
                   content="content about AI", published=datetime.utcnow())


class TestOffline:
    def test_summarize_group_ok(self):
        provider = FakeProvider()
        ov = summarize_group_offline(provider, [_raw()])
        assert ov is not None
        assert ov["title"] == "OpenAI 发布新推理模型"
        assert ov["category"] == "模型发布"
        assert ov["concepts"][0]["difficulty"] == "easy"

    def test_summarize_group_fail_returns_none(self):
        provider = FakeProvider(fail=True)
        assert summarize_group_offline(provider, [_raw(url="https://a/2")]) is None

    def test_invalid_category_falls_back_by_source(self):
        provider = FakeProvider(overview={
            "title": "t", "category": "不存在的分类", "summary": "s",
            "body": "b", "concepts": [], "confidence": 0.5,
        })
        ov = summarize_group_offline(provider, [_raw(source_id="arxiv_ai", url="https://a/3")])
        assert ov["category"] == "论文前沿"


class TestMaterialize:
    def test_creates_news_and_concepts(self, db_session):
        init_db()
        ov = {
            "title": "整合标题", "category": "行业动态", "summary": "摘要",
            "body": "正文", "diagram": "A->B", "confidence": 0.9,
            "quality_score": 0.8, "concepts": [
                {"term": "多模态", "en": "Multimodal", "explanation": "解释",
                 "analogy": "类比", "difficulty": "medium"},
            ],
        }
        n = materialize(db_session, [_raw()], ov, "j")
        db_session.commit()
        assert n.title == "整合标题"
        assert n.multi_source is False
        concepts = db_session.query(Concept).filter_by(news_id=n.id).all()
        assert len(concepts) == 1
        assert concepts[0].term == "多模态"

    def test_multi_source_flag(self, db_session):
        init_db()
        ov = {"title": "t", "category": "行业动态", "summary": "s", "body": "b",
              "diagram": "", "confidence": 0.85, "quality_score": 0.8, "concepts": []}
        g = [_raw(url="https://a/1"), _raw(url="https://b/2")]
        n = materialize(db_session, g, ov, "j")
        db_session.commit()
        assert n.multi_source is True
        assert n.confidence == 0.85


class TestFallback:
    def test_fallback_news(self, db_session):
        init_db()
        n = fallback_news(db_session, [_raw(title="Fallback Title", url="https://c/9",
                                            source_id="techcrunch")], "j")
        db_session.commit()
        assert n.title == "Fallback Title"
        assert n.confidence == 0.4
        assert n.category == "行业动态"
