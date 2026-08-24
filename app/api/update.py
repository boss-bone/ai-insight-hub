"""更新任务 API — 手动触发 + 进度轮询"""
import asyncio
import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UpdateLog
from app.services.update_job import run_update_pipeline

router = APIRouter(prefix="/api/update", tags=["update"])


@router.post("/trigger")
async def trigger_update(session: Session = Depends(get_db)):
    """手动触发一次更新（后台执行，返回 job_id 供轮询）"""
    running = session.query(UpdateLog).filter(UpdateLog.status == "running").first()
    if running:
        return {"job_id": running.job_id, "status": "running", "already_running": True}

    job_id = uuid.uuid4().hex[:12]
    session.add(UpdateLog(job_id=job_id, trigger="manual", status="pending",
                          progress=0, stage="queued"))
    session.commit()
    asyncio.create_task(run_update_pipeline(trigger="manual", job_id=job_id))
    return {"job_id": job_id, "status": "pending", "already_running": False}


@router.get("/latest")
def latest_job(session: Session = Depends(get_db)):
    """最近一次任务（注意：必须定义在 /{job_id} 之前，否则被路径参数路由吞掉）"""
    job = session.query(UpdateLog).order_by(UpdateLog.started_at.desc()).first()
    if not job:
        return {"job_id": None, "status": "none"}
    return _job_payload(job)


@router.get("/{job_id}")
def get_job(job_id: str, session: Session = Depends(get_db)):
    job = session.get(UpdateLog, job_id)
    if not job:
        raise HTTPException(404, "任务不存在")
    return _job_payload(job)


def _job_payload(job: UpdateLog) -> dict:
    try:
        stats = json.loads(job.stats or "{}")
    except json.JSONDecodeError:
        stats = {}
    return {
        "job_id": job.job_id,
        "trigger": job.trigger,
        "status": job.status,
        "progress": job.progress,
        "stage": job.stage,
        "stats": stats,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        "duration_sec": job.duration_sec,
    }
