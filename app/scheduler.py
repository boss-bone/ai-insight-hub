"""APScheduler 定时任务 — 按 config.json 的 cron 每 12h 触发采集"""
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import load_config
from app.services.update_job import run_update_pipeline

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def parse_cron(expr: str) -> CronTrigger:
    """解析 "0 8,20 * * *" → CronTrigger(minute, hour, day, month, day_of_week)"""
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError(f"无法解析 cron 表达式: {expr!r}（需 5 段：分 时 日 月 周）")
    minute, hour, day, month, dow = parts
    return CronTrigger(minute=minute, hour=hour, day=day, month=month, day_of_week=dow)


def start_scheduler():
    """在应用事件循环内启动调度器"""
    global _scheduler
    if _scheduler is not None:
        return
    cfg = load_config()
    if not cfg["schedule"].get("enabled", True):
        logger.info("定时任务已禁用（config.json schedule.enabled=false）")
        return
    trigger = parse_cron(cfg["schedule"]["cron"])
    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(
        run_update_pipeline,
        trigger,
        kwargs={"trigger": "scheduled"},
        id="scheduled_update",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("定时任务已启动: cron=%s", cfg["schedule"]["cron"])


def shutdown_scheduler():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
