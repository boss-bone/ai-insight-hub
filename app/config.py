"""配置加载模块"""
import json
import os
from pathlib import Path
from functools import lru_cache

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@lru_cache(maxsize=1)
def load_config() -> dict:
    """加载 config.json（带缓存）"""
    with open(BASE_DIR / "config.json", "r", encoding="utf-8") as f:
        return json.load(f)


def get_env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


class Settings:
    """运行时设置（环境变量优先）"""

    @property
    def database_url(self) -> str:
        url = get_env("DATABASE_URL", "")
        if url:
            return url
        # 默认使用项目目录下绝对路径，避免受启动 CWD 影响
        return f"sqlite:///{BASE_DIR / 'data' / 'insight.db'}"

    @property
    def deepseek_api_key(self) -> str:
        return get_env("DEEPSEEK_API_KEY", "")

    @property
    def deepseek_model(self) -> str:
        return get_env("DEEPSEEK_MODEL", "deepseek-chat")

    @property
    def minimax_api_key(self) -> str:
        return get_env("MINIMAX_API_KEY", "")

    @property
    def minimax_model(self) -> str:
        return get_env("MINIMAX_MODEL", "MiniMax-M2.5")

    @property
    def minimax_base_url(self) -> str:
        return get_env("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")

    @property
    def schedule_enabled(self) -> bool:
        return get_env("SCHEDULE_ENABLED", "true").lower() == "true"


settings = Settings()
