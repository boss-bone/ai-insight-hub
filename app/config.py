"""配置加载：config.json + .env，Settings 单例。

- config.json 管理：schedule / sources / collection / dedup / model
- .env 管理：API Key、数据库地址、开关（机密不落库）
- 改配置后重启服务生效（V1 配置化管理，无管理后台）
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """全局配置单例（模块级 `settings` 实例）。"""

    def __init__(self):
        load_dotenv(BASE_DIR / ".env")
        self.base_dir = BASE_DIR
        self.config_path = BASE_DIR / "config.json"
        self._raw = self._load_config()

        # ---- server ----
        self.host = os.getenv("HOST", "0.0.0.0")
        self.port = int(os.getenv("PORT", "8000"))
        self.app_env = os.getenv("APP_ENV", "development")

        # ---- database ----
        env_db = os.getenv("DATABASE_URL", "").strip()
        self.database_url = env_db or f"sqlite:///{BASE_DIR / 'data' / 'insight.db'}"

        # ---- schedule ----
        self.schedule_enabled = os.getenv("SCHEDULE_ENABLED", "true").lower() in (
            "1", "true", "yes")

        # ---- model keys / 模型 ----
        self.deepseek_api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
        self.deepseek_model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self.minimax_api_key = os.getenv("MINIMAX_API_KEY", "").strip()
        self.minimax_model = os.getenv("MINIMAX_MODEL", "MiniMax-M2.5")
        self.minimax_base_url = os.getenv(
            "MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")

    # ---------- config.json 读取 ----------
    def _load_config(self) -> dict:
        with open(self.config_path, encoding="utf-8") as f:
            return json.load(f)

    @property
    def schedule(self) -> dict:
        return self._raw.get("schedule", {})

    @property
    def cron(self) -> str:
        return self.schedule.get("cron", "0 7,22 * * *")

    @property
    def sources(self) -> list:
        return self._raw.get("sources", [])

    def enabled_sources(self) -> list:
        return [s for s in self.sources if s.get("enabled", True)]

    def get_source(self, source_id: str) -> dict | None:
        for s in self.sources:
            if s["id"] == source_id:
                return s
        return None

    @property
    def collection(self) -> dict:
        return self._raw.get("collection", {})

    @property
    def since(self) -> str:
        return self.collection.get("since", "2026-08-01")

    @property
    def max_items_per_source(self) -> int:
        return int(self.collection.get("max_items_per_source", 30))

    @property
    def concurrency(self) -> int:
        return int(self.collection.get("concurrency", 5))

    @property
    def ai_keywords(self) -> list:
        return self.collection.get("ai_keywords", ["AI", "LLM", "人工智能"])

    @property
    def dedup(self) -> dict:
        return self._raw.get("dedup", {})

    @property
    def title_similarity_threshold(self) -> float:
        return float(self.dedup.get("title_similarity_threshold", 0.85))

    @property
    def use_semantic(self) -> bool:
        return bool(self.dedup.get("use_semantic", False))

    @property
    def model(self) -> dict:
        return self._raw.get("model", {})

    @property
    def batch_provider(self) -> str:
        return self.model.get("batch_provider", "deepseek")

    @property
    def agent_provider(self) -> str:
        return self.model.get("agent_provider", "minimax")

    @property
    def daily_token_budget(self) -> int:
        return int(self.model.get("daily_token_budget", 500000))

    @property
    def per_task_token_limit(self) -> int:
        return int(self.model.get("per_task_token_limit", 150000))


settings = Settings()
