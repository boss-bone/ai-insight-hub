"""配置加载模块：读取 config.json 与 .env 环境变量。"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = BASE_DIR / "config.json"


class Config:
    """全局配置对象，支持通过环境变量 AIH_CONFIG 指定自定义配置文件路径。"""

    def __init__(self, config_path: Path | str | None = None):
        load_dotenv(BASE_DIR / ".env")
        self.path = Path(config_path) if config_path else Path(
            os.getenv("AIH_CONFIG", DEFAULT_CONFIG_PATH)
        )
        if not self.path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.path}")
        with open(self.path, "r", encoding="utf-8") as f:
            self._data: Dict[str, Any] = json.load(f)

    @property
    def site(self) -> Dict[str, Any]:
        return self._data.get("site", {})

    @property
    def collector(self) -> Dict[str, Any]:
        return self._data.get("collector", {})

    @property
    def sources(self) -> List[Dict[str, Any]]:
        return self.collector.get("sources", [])

    @property
    def processor(self) -> Dict[str, Any]:
        return self._data.get("processor", {})

    @property
    def llm(self) -> Dict[str, Any]:
        return self._data.get("llm", {})

    @property
    def server(self) -> Dict[str, Any]:
        return self._data.get("server", {})

    # ---- 便捷方法 ----
    def api_key(self) -> str | None:
        """读取模型 API Key，优先环境变量，其次配置文件。"""
        cfg = self.llm
        key = os.getenv(cfg.get("api_key_env", ""), "")
        if key:
            return key
        return cfg.get("api_key") or None

    def source_by_id(self, source_id: str) -> Dict[str, Any] | None:
        for s in self.sources:
            if s["id"] == source_id:
                return s
        return None

    def enabled_sources(self) -> List[Dict[str, Any]]:
        return [s for s in self.sources if s.get("enabled", True)]

    @property
    def db_path(self) -> Path:
        db = self.server.get("database", "data/insight.db")
        p = Path(db)
        if not p.is_absolute():
            p = BASE_DIR / p
        return p

    @property
    def port(self) -> int:
        return int(self.server.get("port", 8000))

    @property
    def host(self) -> str:
        return self.server.get("host", "0.0.0.0")


config = Config()
