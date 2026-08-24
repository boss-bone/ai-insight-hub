"""API 接口测试（列表 / 详情 / 元信息 / Agent 降级）"""
from datetime import datetime

from app.database import SessionLocal
from app.services.summarizer import create_news_from_overview


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_meta(client):
    r = client.get("/api/meta")
    assert r.status_code == 200
    data = r.json()
    assert data["total_news"] >= 1
    assert "模型发布" in data["categories"]


def test_list_news(client):
    r = client.get("/api/news")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    item = data["items"][0]
    assert item["id"]
    assert item["title"]
    assert "source_names" in item
    assert "source_links" in item


def test_list_filter_category(client):
    r = client.get("/api/news", params={"category": "模型发布"})
    assert r.status_code == 200
    assert r.json()["total"] >= 1
    for it in r.json()["items"]:
        assert it["category"] == "模型发布"


def test_list_search(client):
    r = client.get("/api/news", params={"q": "开源"})
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_list_pagination(client):
    r = client.get("/api/news", params={"page": 1, "page_size": 1})
    data = r.json()
    assert data["page_size"] == 1
    assert len(data["items"]) <= 1


def test_get_news_detail(client):
    r = client.get("/api/news")
    nid = r.json()["items"][0]["id"]
    d = client.get(f"/api/news/{nid}")
    assert d.status_code == 200
    body = d.json()
    assert body["title"]
    assert "body" in body and body["body"]
    assert body["diagram"]["steps"]  # 逻辑图已存储
    assert body["terms"]  # 概念解释
    assert body["confidence"]["notes"]
    # 信息来源可跳转：source_links 与 source_names 对齐且携带原文 URL
    assert body["source_links"]
    assert len(body["source_links"]) == len(body["source_names"])
    assert body["source_links"][0]["name"]
    assert body["source_links"][0]["url"].startswith("http")


def test_get_news_404(client):
    r = client.get("/api/news/999999")
    assert r.status_code == 404


def test_agent_ask_returns_answer(client):
    """无 API Key 时 Agent 接口应返回 503 而非 500（友好降级）"""
    import os
    if not os.environ.get("DEEPSEEK_API_KEY") and not os.environ.get("MINIMAX_API_KEY"):
        r = client.post("/api/agent/ask", json={
            "news_id": 1, "question": "什么是 MoE？", "history": [],
        })
        assert r.status_code == 503
    else:
        r = client.post("/api/agent/ask", json={
            "news_id": 1, "question": "什么是 MoE？", "history": [],
        })
        assert r.status_code in (200, 503)


def test_agent_ask_validation(client):
    r = client.post("/api/agent/ask", json={"news_id": 1, "question": ""})
    assert r.status_code == 422
