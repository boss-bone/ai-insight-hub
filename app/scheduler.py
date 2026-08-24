"""APScheduler 定时任务：解析 config.json cron，07:00/22:00 触发。

时区固定 Asia/Shanghai（与 DeepSeek 峰谷定价时段对齐：避开 9-12 / 14-18 高峰）。
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.services.update_job import new_job_id, run_update_async

TZ = "Asia/Shanghai"

_scheduler: BackgroundScheduler | None = None


def _trigger_scheduled_job() -> None:
    job_id = new_job_id("schedule")
    run_update_async(job_id, trigger="schedule")


def start_scheduler() -> BackgroundScheduler:
    """启动后台调度器（幂等）。返回实例。"""
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    sched = BackgroundScheduler(timezone=TZ)
    cron = settings.cron
    sched.add_job(
        _trigger_scheduled_job,
        CronTrigger.from_crontab(cron, timezone=TZ),
        id="daily_update",
        replace_existing=True,
    )
    sched.start()
    _scheduler = sched
    return sched


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
