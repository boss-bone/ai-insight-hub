"""API 集成测试（使用独立临时数据库，不污染主库）。"""
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 在导入 app 前设置独立配置（临时目录 + 关闭自动采集）
_TMP = tempfile.mkdtemp(prefix="aih-test-")
os.environ["AIH_CONFIG"] = str(Path(_TMP) / "config.json")

import json

CONFIG = {
    "site": {"name": "AI 洞察站测试"},
    "collector": {
        "enabled": False,  # 测试中不启动定时采集
        "collect_on_start": False,
        "frequency_hours": 12,
        "sources": [],
    },
    "processor": {"dedup_threshold": 0.85, "relevance_threshold": 0.6, "max_terms": 8},
    "llm": {"provider": "deepseek", "model": "deepseek-chat",
            "base_url": "https://api.deepseek.com/v1/chat/completions",
            "api_key_env": "DEEPSEEK_API_KEY", "timeout": 60, "max_retries": 2},
    "server": {"host": "0.0.0.0", "port": 8000, "database": os.path.join(_TMP, "test.db")},
}
with open(os.environ["AIH_CONFIG"], "w", encoding="utf-8") as f:
    json.dump(CONFIG, f, ensure_ascii=False)

from backend import database as db
from backend.main import app

# 清空数据库（首次导入即创建）
conn = db._get_conn()
conn.execute("DELETE FROM items")
conn.execute("DELETE FROM notifications")
conn.execute("DELETE FROM sources")
conn.execute("DELETE FROM sqlite_sequence")  # 重置自增，保证 id 从 1 开始
conn.commit()

# 插入测试数据
ITEM_ID = db.insert_item({
    "title": "测试：DeepSeek 发布新一代推理模型",
    "summary": "DeepSeek 发布新一代推理模型，性能大幅提升。",
    "content": "## 背景概述\n测试内容\n## 核心要点\n- 要点1\n## 技术细节\n- 细节1\n## 影响分析\n- 影响1",
    "category": "模型发布",
    "url": "https://example.com/deepseek-v4",
    "source_ids": ["deepseek", "test"],
    "source_names": ["DeepSeek", "测试源"],
    "published_at": "2026-08-24T00:00:00+00:00",
    "quality": 0.95,
    "terms": [{"term": "推理模型", "abbreviation": "Reasoning", "explanation": "能逐步思考的模型", "analogy": "做题先打草稿", "difficulty": "easy"}],
})
db.add_notification("发现 1 条新的 AI 资讯", 1, 1)


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


class TestApi:
    def test_health(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

    def test_meta(self, client):
        r = client.get("/api/meta")
        d = r.json()
        assert d["total_items"] >= 1
        assert d["notification"]["new_count"] == 1
        assert "模型发布" in d["categories"]

    def test_list_items(self, client):
        r = client.get("/api/items", params={"page": 1, "page_size": 10})
        d = r.json()
        assert d["total"] >= 1
        assert d["items"][0]["is_multi_source"] is True

    def test_search(self, client):
        r = client.get("/api/items", params={"q": "DeepSeek"})
        assert r.json()["total"] >= 1

    def test_category_filter(self, client):
        r = client.get("/api/items", params={"category": "模型发布"})
        assert r.json()["total"] >= 1

    def test_source_filter(self, client):
        r = client.get("/api/items", params={"source": "deepseek"})
        assert r.json()["total"] >= 1

    def test_detail(self, client):
        r = client.get(f"/api/items/{ITEM_ID}")
        assert r.status_code == 200
        d = r.json()
        assert d["terms"][0]["term"] == "推理模型"
        assert "## 背景概述" in d["content"]

    def test_detail_404(self, client):
        r = client.get("/api/items/99999")
        assert r.status_code == 404

    def test_ask(self, client):
        r = client.post(f"/api/items/{ITEM_ID}/ask", json={"question": "这是什么？"})
        assert r.status_code == 200
        assert r.json()["conversation"][-1]["role"] == "assistant"

    def test_ask_empty(self, client):
        r = client.post(f"/api/items/{ITEM_ID}/ask", json={"question": "  "})
        assert r.status_code == 422

    def test_collect_disabled(self, client):
        # 无数据源时采集返回空统计而不是报错
        r = client.post("/api/admin/collect")
        assert r.status_code == 200
