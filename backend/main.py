"""AI Insight Hub 后端入口。

启动方式：
    python run.py
或：
    uvicorn backend.main:app --port 8000
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import router as api_router
from .config import config
from .scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="AI 洞察站 API",
    description="面向产品经理的一站式 AI 资讯聚合平台",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开源默认宽松，生产可收紧
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# 前端静态资源（Vite 构建产物）
STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
else:
    # 开发模式：前端未构建时提示
    @app.get("/")
    async def dev_hint():
        return {
            "message": "AI 洞察站后端已启动",
            "docs": "/docs",
            "hint": "前端未构建。构建方式：cd frontend && npm install && npm run build",
        }


@app.on_event("startup")
async def on_startup() -> None:
    start_scheduler()
