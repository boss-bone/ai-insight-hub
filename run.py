#!/usr/bin/env python
"""AI Insight Hub 启动入口。

用法：
    python run.py            # 开发模式（默认端口 8000）
    python run.py --port 9000
"""
from __future__ import annotations

import argparse
import uvicorn

from backend.config import config


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Insight Hub")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--reload", action="store_true", help="开发热重载")
    args = parser.parse_args()

    host = args.host or config.host
    port = args.port or config.port
    print(f"🚀 AI 洞察站启动中: http://{host}:{port}  (Docs: /docs)")
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=args.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
