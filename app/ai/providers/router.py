"""AI Provider 路由 — 按任务类型选择模型（V1 简化版）"""
from app.ai.base import ProviderRegistry
from app.ai.providers import DeepSeekProvider, MiniMaxProvider  # noqa: F401 — 导入即注册

from app.config import load_config

# 任务 → (首选, 备选)
TASK_ROUTES = {
    "summarize":  ("deepseek", "minimax"),
    "dedup":      ("deepseek", "deepseek"),
    "concept":    ("deepseek", "deepseek"),
    "agent_chat": ("minimax", "deepseek"),
    "title":      ("deepseek", "deepseek"),
}


def get_provider(task: str):
    """获取任务对应的 provider（首选不可用则降级备选）"""
    cfg = load_config()
    primary, fallback = TASK_ROUTES.get(task, ("deepseek", "deepseek"))
    try:
        return ProviderRegistry.get(primary)
    except KeyError:
        try:
            return ProviderRegistry.get(fallback)
        except KeyError:
            raise RuntimeError(f"任务 {task} 无可用模型 provider")
