"""AI 洞察站 — FastAPI 入口（后端 + 静态前端 + SQLite 单进程部署）"""
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import agent, news, update
from app.config import load_config
from app.database import SessionLocal, init_db
from app.models import UpdateLog
from app.scheduler import shutdown_scheduler, start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _recover_stale_jobs():
    """启动时恢复中断任务：上次进程退出时遗留的 running/pending 任务标记为 failed"""
    db = SessionLocal()
    try:
        rows = db.query(UpdateLog).filter(UpdateLog.status.in_(["running", "pending"])).all()
        for r in rows:
            r.status = "failed"
            r.stage = "interrupted (服务重启)"
            r.finished_at = datetime.utcnow()
        if rows:
            db.commit()
            logger.info("已恢复 %d 个中断的更新任务", len(rows))
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = load_config()
    logger.info("启动 %s", cfg["app"]["name"])
    init_db()
    _recover_stale_jobs()
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(title="AI 洞察站", description="AI 资讯聚合平台 · AI Insight Hub", lifespan=lifespan)

app.include_router(news.router)
app.include_router(agent.router)
app.include_router(update.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "name": "AI Insight Hub"}


@app.get("/")
def index():
    return FileResponse(str(STATIC_DIR / "index.html"))


# 静态资源（JS/CSS 等）
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
