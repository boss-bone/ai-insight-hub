"""pytest 全局配置 — 使用独立临时数据库，避免污染本地演示数据"""
import os
import sys
import tempfile
from pathlib import Path

# 必须在导入任何 app 模块之前设置（engine 在导入时创建）
_tmp = tempfile.mkdtemp(prefix="aihub_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SCHEDULE_ENABLED"] = "false"  # 测试不启动定时任务

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import SessionLocal, init_db  # noqa: E402
from app.services.summarizer import create_news_from_overview  # noqa: E402
from datetime import datetime  # noqa: E402


def _seed(session):
    demo = {
        "group": [{
            "source_id": "test_src",
            "title": "Test AI model released with open weights",
            "url": "https://example.com/test-1",
            "published": datetime.utcnow(),
            "content": "A test news item about an AI model release with open weights.",
        }],
        "data": {
            "title": "测试：开源模型发布",
            "category": "模型发布",
            "summary": "测试摘要内容。",
            "sections": {
                "overview": "测试概述。",
                "key_points": ["要点1", "要点2"],
                "deep_dive": {"concept": "MoE", "content": "大白话解释。"},
                "impact": {"users": "用户影响", "pm": "PM 影响", "industry": "行业影响"},
                "risks": ["风险1"],
            },
            "diagram": {"title": "测试流程图", "steps": [["输入", "用户提问"], ["输出", "回答"]]},
            "terms": [
                {"term": "MoE", "en": "Mixture of Experts", "explanation": "混合专家架构。",
                 "analogy": "分科室就诊。", "difficulty": "medium"},
            ],
            "confidence": {"multi_source": False, "notes": "单源测试数据。"},
        },
    }
    create_news_from_overview(session, demo["group"], demo["data"])


@pytest.fixture(scope="session")
def client():
    init_db()
    db = SessionLocal()
    try:
        _seed(db)
    finally:
        db.close()

    from app.main import app
    with TestClient(app) as c:
        yield c
