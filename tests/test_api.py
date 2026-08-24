"""API 集成测试（6 用例）：health / 列表筛选 / 详情 / Agent 问答 / 更新任务。"""
from app.ai.base import ProviderRegistry
from app.database import SessionLocal, init_db
from app.models import Concept, News

from fake_provider import FakeProvider


def _seed_news(n=2, keyword="OpenAI"):
    s = SessionLocal()
    for i in range(n):
        news = News(
            title=f"测试资讯 {i} 号：{keyword} 发布新模型",
            category="模型发布" if i % 2 == 0 else "行业动态",
            summary="这是一段摘要内容",
            body="## 背景\n正文内容",
            diagram="A -> B",
            confidence=0.8,
            quality_score=0.7,
            source_ids='["openai"]',
            source_names='["OpenAI Blog"]',
            source_urls='["https://openai.com/news/"]',
            multi_source=False,
        )
        s.add(news)
        s.flush()
        s.add(Concept(news_id=news.id, term="大语言模型", en="LLM",
                      explanation="解释", analogy="类比", difficulty="easy"))
    s.commit()
    s.close()


class TestHealth:
    def test_health(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["app"] == "ai-insight-hub"


class TestNews:
    def test_list_empty(self, client):
        r = client.get("/api/news")
        assert r.status_code == 200
        assert r.json()["total"] == 0

    def test_list_and_detail(self, client):
        init_db()
        _seed_news(2)
        r = client.get("/api/news")
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 2
        first = body["items"][0]
        assert first["source_links"] and first["source_links"][0]["url"].startswith("http")

        d = client.get(f"/api/news/{first['id']}")
        assert d.status_code == 200
        detail = d.json()
        assert detail["concepts"] and detail["concepts"][0]["term"] == "大语言模型"
        assert detail["diagram"] == "A -> B"
        assert detail["confidence"] == 0.8

    def test_filters(self, client):
        init_db()
        _seed_news(2)
        r = client.get("/api/news", params={"category": "行业动态"})
        assert r.json()["total"] == 1

        r2 = client.get("/api/news", params={"keyword": "不存在的关键词"})
        assert r2.json()["total"] == 0

        r3 = client.get("/api/news", params={"keyword": "OpenAI"})
        assert r3.json()["total"] == 2

    def test_detail_404(self, client):
        r = client.get("/api/news/99999")
        assert r.status_code == 404


class TestAgent:
    def test_ask(self, client, monkeypatch):
        monkeypatch.setitem(ProviderRegistry._providers, "mock", FakeProvider())
        r = client.post("/api/agent/ask", json={"question": "什么是大模型？"})
        assert r.status_code == 200
        body = r.json()
        assert body["answer"] == "这是测试回答。"
        assert body["provider"] == "fake"


class TestUpdate:
    def test_trigger_and_status(self, client, monkeypatch):
        triggered = {}

        def fake_async(job_id, trigger="manual", only_source_ids=None):
            triggered["job_id"] = job_id

        monkeypatch.setattr("app.api.update.run_update_async", fake_async)
        r = client.post("/api/update/trigger")
        assert r.status_code == 200
        job_id = r.json()["job_id"]
        assert triggered.get("job_id") == job_id

        latest = client.get("/api/update/latest")
        assert latest.status_code == 200
        assert latest.json()["job_id"] == job_id
        assert latest.json()["status"] in ("running", "pending")

        one = client.get(f"/api/update/{job_id}")
        assert one.status_code == 200
        assert one.json()["trigger"] == "manual"
