"""更新任务 API：POST /trigger、GET /latest、GET /{job_id}。

★ 路由顺序坑：/latest 必须定义在 /{job_id} 之前，否则被路径参数吞掉。
"""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UpdateLog
from app.services.update_job import new_job_id, run_update_async

router = APIRouter(prefix="/api/update", tags=["update"])


def _log_dict(log: UpdateLog) -> dict:
    try:
        stats = json.loads(log.stats or "{}")
    except Exception:
        stats = {}
    return {
        "job_id": log.job_id,
        "trigger": log.trigger,
        "status": log.status,
        "progress": log.progress,
        "stage": log.stage,
        "stats": stats,
        "duration": log.duration,
        "created_at": log.created_at.isoformat() if log.created_at else None,
        "finished_at": log.finished_at.isoformat() if log.finished_at else None,
    }


@router.post("/trigger")
def trigger_update(db: Session = Depends(get_db)):
    """手动触发一次 采集→去重→整合→入库（后台线程执行）。"""
    job_id = new_job_id("manual")
    db.add(UpdateLog(job_id=job_id, trigger="manual", status="running",
                     progress=0, stage="pending"))
    db.commit()
    run_update_async(job_id, trigger="manual")
    return {"job_id": job_id, "status": "started"}


@router.get("/latest")
def latest_job(db: Session = Depends(get_db)):
    log = db.query(UpdateLog).order_by(UpdateLog.id.desc()).first()
    if not log:
        raise HTTPException(404, "暂无更新任务")
    return _log_dict(log)


@router.get("/{job_id}")
def job_status(job_id: str, db: Session = Depends(get_db)):
    log = db.query(UpdateLog).filter_by(job_id=job_id).first()
    if not log:
        raise HTTPException(404, "任务不存在")
    return _log_dict(log)
