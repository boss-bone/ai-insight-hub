"""FastAPI 入口：init_db + 恢复僵尸任务 + 启动调度器 + 静态首页。"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.services.update_job import recover_stale_jobs

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    n = recover_stale_jobs()
    if n:
        print(f"[startup] 已恢复 {n} 个僵尸更新任务 (-> failed)")
    if settings.schedule_enabled:
        from app.scheduler import start_scheduler
        sched = start_scheduler()
        print(f"[startup] 调度器已启动 cron={settings.cron} (Asia/Shanghai)")
    yield
    from app.scheduler import stop_scheduler
    stop_scheduler()


app = FastAPI(
    title="AI 洞察站 (AI Insight Hub)",
    version="1.0",
    lifespan=lifespan,
)


@app.get("/api/health")
def health():
    from app.ai.providers.router import configured
    return {
        "status": "ok",
        "app": "ai-insight-hub",
        "version": "1.0",
        "batch_provider": settings.batch_provider,
        "batch_configured": configured("batch"),
        "agent_provider": settings.agent_provider,
        "agent_configured": configured("agent"),
        "schedule_enabled": settings.schedule_enabled,
        "schedule_cron": settings.cron,
    }


from app.api import agent, news, update  # noqa: E402

app.include_router(news.router)
app.include_router(agent.router)
app.include_router(update.router)

# 静态前端兜底（必须最后挂载，API 路由优先匹配）
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
