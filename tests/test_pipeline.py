"""更新管道测试 — 状态机流转（mock 采集与整合，避免真实网络/模型调用）"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal  # noqa: E402
from app.models import UpdateLog  # noqa: E402
from app.services import update_job  # noqa: E402


class FakeCollector:
    """模拟采集：返回 3 个原始条目"""
    async def collect(self, session, job_id=""):
        from app.models import RawItem
        from datetime import datetime
        titles = ["Fake AI news item zero", "Robot policy paper released", "Open source VLM framework"]
        for i, t in enumerate(titles):
            session.add(RawItem(
                job_id=job_id, source_id="test_src", title=t, url=f"https://fake.com/{i}",
                content="fake content about AI model", fetched_at=datetime.utcnow(),
            ))
        session.commit()
        return {"total_sources": 1, "ok_sources": 1, "fail_sources": 0,
                "raw_items": len(titles), "source_status": {"test_src": {"ok": True, "count": len(titles)}}}


class FakeSummarizer:
    """模拟整合：每组合并出一条 News"""
    async def summarize_group(self, group):
        from app.database import SessionLocal
        from app.services.summarizer import create_news_fallback
        db = SessionLocal()
        try:
            return create_news_fallback(db, group)
        finally:
            db.close()


def test_pipeline_state_machine(monkeypatch):
    monkeypatch.setattr(update_job.collector, "collect", FakeCollector().collect)
    monkeypatch.setattr(update_job.summarizer, "summarize_group", FakeSummarizer().summarize_group)

    job_id = asyncio.run(update_job.run_update_pipeline(trigger="manual", job_id="testjob123"))
    assert job_id == "testjob123"

    db = SessionLocal()
    try:
        job = db.get(UpdateLog, "testjob123")
        assert job.status == "done"
        assert job.progress == 100
        assert job.trigger == "manual"
        assert job.stage == "storing"
        import json
        stats = json.loads(job.stats)
        assert stats["raw_items"] == 3
        # 3 条 fake 条目 → 3 组（标题不同）→ 3 条新闻
        assert stats["created"] == 3
        assert stats["ok_sources"] == 1
        assert job.duration_sec >= 0
    finally:
        db.close()


def test_pipeline_handles_exception(monkeypatch):
    """collector 抛异常 → 任务标记 failed 而非崩溃"""
    async def boom(session, job_id=""):
        raise RuntimeError("network down")

    monkeypatch.setattr(update_job.collector, "collect", boom)

    asyncio.run(update_job.run_update_pipeline(trigger="manual", job_id="failjob"))
    db = SessionLocal()
    try:
        job = db.get(UpdateLog, "failjob")
        assert job.status == "failed"
        assert "error" in job.stage
        assert job.finished_at is not None
    finally:
        db.close()
