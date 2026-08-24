"""流水线单测（4 用例）：全链路 mock / 进度统计 / 异常标记 / 僵尸恢复。"""
import json

from app.database import SessionLocal, init_db
from app.models import RawItem, UpdateLog
from app.services.update_job import recover_stale_jobs, run_update


def _seed_raw(job_id="job-x"):
    s = SessionLocal()
    s.add(RawItem(job_id=job_id, source_id="s1", title="T1",
                  url=f"https://x/{job_id}", content="c"))
    s.commit()
    s.close()


class TestPipeline:
    def test_run_update_done(self, monkeypatch):
        init_db()
        _seed_raw()

        def fake_collect(session, job_id, only_source_ids=None, **kw):
            return {"s1": {"fetched": 1, "kept": 1, "error": None}}

        def fake_group(items, threshold=0.85, use_semantic=False):
            return [list(items)]

        def fake_summarize(provider, group, job_id=""):
            return {"title": "T", "category": "行业动态", "summary": "S",
                    "body": "B", "diagram": "", "confidence": 0.8,
                    "quality_score": 0.7, "concepts": []}

        monkeypatch.setattr("app.services.collector.collect", fake_collect)
        monkeypatch.setattr("app.services.deduper.group_items", fake_group)
        monkeypatch.setattr("app.services.summarizer.summarize_group_offline", fake_summarize)

        res = run_update("job-x", trigger="schedule")
        assert res["status"] == "done"

        s = SessionLocal()
        log = s.query(UpdateLog).filter_by(job_id="job-x").first()
        assert log.status == "done"
        assert log.progress == 100
        assert log.trigger == "schedule"
        stats = json.loads(log.stats)
        assert stats["news_created"] == 1
        assert stats["raw_total"] == 1
        s.close()

    def test_run_update_error_marks_failed(self, monkeypatch):
        init_db()
        _seed_raw(job_id="job-err")

        def bad_collect(session, job_id, only_source_ids=None, **kw):
            raise RuntimeError("network down")

        monkeypatch.setattr("app.services.collector.collect", bad_collect)
        res = run_update("job-err")
        assert res["status"] == "failed"

        s = SessionLocal()
        log = s.query(UpdateLog).filter_by(job_id="job-err").first()
        assert log.status == "failed"
        assert log.stage == "error"
        assert "network down" in (log.stats or "")
        s.close()

    def test_recover_stale_jobs(self):
        init_db()
        s = SessionLocal()
        s.add(UpdateLog(job_id="job-zombie", trigger="manual",
                        status="running", progress=30, stage="summarize"))
        s.commit()
        n = recover_stale_jobs()
        assert n >= 1
        log = s.query(UpdateLog).filter_by(job_id="job-zombie").first()
        assert log.status == "failed"
        assert log.stage == "interrupted"
        s.close()
