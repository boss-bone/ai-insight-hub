"""更新任务管道 — 手动 / 定时触发统一入口，串起 采集→去重→AI整合→入库"""
import asyncio
import json
import logging
import time
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import RawItem, UpdateLog
from app.services import collector, deduper, summarizer

logger = logging.getLogger(__name__)

STAGE_LABELS = {
    "connecting": "连接信息源",
    "collecting": "采集数据",
    "summarizing": "AI 整合",
    "storing": "入库发布",
}


async def run_update_pipeline(trigger: str = "scheduled", job_id: str | None = None) -> str:
    """执行一次完整更新流程（在后台任务中运行）"""
    job_id = job_id or uuid.uuid4().hex[:12]
    db = SessionLocal()
    try:
        job = _init_job(db, job_id, trigger)
        start = time.time()

        # ---- 采集 ----
        job.status, job.stage, job.progress = "running", "collecting", 15
        db.commit()
        stats = await collector.collect(db, job_id=job_id)
        job.progress = 50
        _merge_stats(job, stats)
        db.commit()

        # ---- 去重 + AI 整合 ----
        job.stage, job.progress = "summarizing", 55
        db.commit()
        raw_items = _load_job_raw_items(db, job_id)
        existing_titles = deduper.load_existing_news_titles(db)
        groups = deduper.group_items(raw_items, existing_titles)
        created = await _summarize_groups(db, groups, job)
        _merge_stats(job, {"groups": len(groups), "created": len(created)})

        # ---- 入库发布 ----
        job.stage, job.progress = "storing", 95
        db.commit()

        job.status, job.progress = "done", 100
        job.finished_at = datetime.utcnow()
        job.duration_sec = int(time.time() - start)
        db.commit()
        logger.info("更新任务完成 job=%s trigger=%s created=%d groups=%d", job_id, trigger, len(created), len(groups))
    except Exception as e:  # noqa: BLE001
        logger.exception("更新管道失败 job=%s", job_id)
        job = db.get(UpdateLog, job_id)
        if job:
            job.status = "failed"
            job.stage = f"error: {str(e)[:150]}"
            job.finished_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()
    return job_id


def _init_job(db: Session, job_id: str, trigger: str) -> UpdateLog:
    job = db.get(UpdateLog, job_id)
    if job is None:
        job = UpdateLog(job_id=job_id, trigger=trigger, status="running", progress=0, stage="connecting")
        db.add(job)
        db.commit()
    return job


def _merge_stats(job: UpdateLog, stats: dict):
    try:
        merged = {**json.loads(job.stats or "{}"), **stats}
    except json.JSONDecodeError:
        merged = stats
    job.stats = json.dumps(merged, ensure_ascii=False)


def _load_job_raw_items(db: Session, job_id: str) -> list[dict]:
    rows = db.query(RawItem).filter(RawItem.job_id == job_id).all()
    return [
        {"source_id": r.source_id, "title": r.title, "url": r.url, "content": r.content or "", "published": r.fetched_at}
        for r in rows
    ]


async def _summarize_groups(db: Session, groups: list[list[dict]], job: UpdateLog) -> list:
    """并发整合（限制 4 路），每完成一组更新一次进度"""
    created = []
    sem = asyncio.Semaphore(4)
    total = len(groups)

    async def _one(idx, group):
        async with sem:
            news = await summarizer.summarize_group(group)
            if news:
                created.append(news)
            # 进度推进
            job.progress = min(90, 55 + int(30 * (idx + 1) / total))
            db.commit()
            return news

    if groups:
        await asyncio.gather(*[_one(i, g) for i, g in enumerate(groups)])
    return created
