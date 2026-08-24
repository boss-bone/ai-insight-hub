"""更新流水线编排：采集→去重→整合→入库，进度/统计/日志（UpdateLog）。

- 独立线程执行（API trigger / 调度器共用）
- LLM 调用并发（线程池），DB 写入统一在主线程（避免跨线程 session 竞态）
- 异常不中断：单组失败降级 fallback，整体失败标记 failed
"""
import concurrent.futures
import json
import time
from datetime import datetime

from app.ai.providers.router import get_provider
from app.config import settings
from app.database import SessionLocal
from app.models import UpdateLog

_SUMMARIZE_WORKERS = 4


def new_job_id(trigger: str = "manual") -> str:
    return f"{trigger}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


# ---------------- 日志工具 ----------------
def _set(session, job_id: str, **kwargs):
    log = session.query(UpdateLog).filter_by(job_id=job_id).first()
    if not log:
        return
    for k, v in kwargs.items():
        setattr(log, k, v)
    if kwargs.get("status") in ("done", "failed"):
        log.finished_at = datetime.utcnow()
    session.commit()


def _update_stats(session, job_id: str, stats: dict):
    log = session.query(UpdateLog).filter_by(job_id=job_id).first()
    if log:
        log.stats = json.dumps(stats, ensure_ascii=False)
        session.commit()


# ---------------- 流水线 ----------------
def run_update(job_id: str, trigger: str = "manual",
               only_source_ids: list[str] | None = None) -> dict:
    """完整更新流程（阻塞）。内部自建 session，独立线程调用安全。"""
    session = SessionLocal()
    try:
        existing = session.query(UpdateLog).filter_by(job_id=job_id).first()
        if not existing:
            session.add(UpdateLog(job_id=job_id, trigger=trigger, status="running",
                                  progress=0, stage="pending"))
            session.commit()

        start = time.time()
        stats: dict = {}
        _set(session, job_id, progress=5, stage="collect", status="running")

        # 1) 采集
        from app.services.collector import collect
        results = collect(session, job_id, only_source_ids=only_source_ids)
        raw_total = sum(v["kept"] for v in results.values())
        stats["sources"] = results
        stats["raw_total"] = raw_total
        _update_stats(session, job_id, stats)
        _set(session, job_id, progress=35, stage="dedup")

        # 2) 去重聚类
        from app.services.deduper import group_items
        from app.models import RawItem
        items = session.query(RawItem).filter_by(job_id=job_id).all()
        groups = group_items(items, threshold=settings.title_similarity_threshold,
                             use_semantic=settings.use_semantic)
        stats["groups"] = len(groups)
        stats["dedup_ratio"] = round(raw_total / len(groups), 2) if groups else 0.0
        _update_stats(session, job_id, stats)
        _set(session, job_id, progress=45, stage="summarize")

        # 3) 整合（并发 LLM 调用，主线程入库）
        provider = get_provider("batch")
        from app.services.summarizer import (fallback_news, materialize,
                                             summarize_group_offline)
        with concurrent.futures.ThreadPoolExecutor(max_workers=_SUMMARIZE_WORKERS) as ex:
            futures = [
                ex.submit(summarize_group_offline, provider, g, job_id)
                for g in groups
            ]
            overviews = [f.result() for f in futures]

        news_created = fallback_count = 0
        for g, ov in zip(groups, overviews):
            try:
                if ov:
                    materialize(session, g, ov, job_id)
                    news_created += 1
                else:
                    fallback_news(session, g, job_id)
                    fallback_count += 1
            except Exception:
                session.rollback()
                try:
                    fallback_news(session, g, job_id)
                    fallback_count += 1
                    session.commit()
                except Exception:
                    session.rollback()
        session.commit()

        stats["news_created"] = news_created
        stats["fallback_count"] = fallback_count
        duration = round(time.time() - start, 1)
        _update_stats(session, job_id, stats)
        _set(session, job_id, progress=100, stage="done", status="done",
             duration=duration)
        return {"job_id": job_id, "status": "done", "stats": stats}
    except Exception as e:
        session.rollback()
        stats["error"] = f"{type(e).__name__}: {e}"
        _update_stats(session, job_id, stats)
        _set(session, job_id, status="failed", stage="error",
             duration=round(time.time() - start, 1) if "start" in dir() else None)
        return {"job_id": job_id, "status": "failed", "error": str(e)}
    finally:
        session.close()


def run_update_async(job_id: str, trigger: str = "manual",
                     only_source_ids: list[str] | None = None) -> None:
    """后台线程执行（fire-and-forget）。"""
    import threading
    t = threading.Thread(target=run_update, args=(job_id, trigger),
                         kwargs={"only_source_ids": only_source_ids},
                         daemon=True)
    t.start()


def recover_stale_jobs() -> int:
    """进程重启时恢复僵尸任务：running/pending → failed(interrupted)。"""
    session = SessionLocal()
    try:
        rows = session.query(UpdateLog).filter(
            UpdateLog.status.in_(["running", "pending"])
        ).all()
        for r in rows:
            r.status = "failed"
            r.stage = "interrupted"
            r.finished_at = datetime.utcnow()
        session.commit()
        return len(rows)
    finally:
        session.close()
