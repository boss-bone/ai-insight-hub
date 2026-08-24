"""Provider 路由：显式导入两个 Provider 触发注册 + Mock 兜底。

踩坑记录：Provider 未注册（缺 __init__.py / 未显式导入）→ 此处统一显式导入。
"""
from app.ai.base import ProviderRegistry, TASK_ROUTES
from app.ai.providers.deepseek import DeepSeekProvider
from app.ai.providers.minimax import MiniMaxProvider
from app.ai.providers.mock import MockProvider

# 显式导入并注册（构造轻量，Key 缺失时 is_available=False 自然回退 Mock）
ProviderRegistry.register(DeepSeekProvider())
ProviderRegistry.register(MiniMaxProvider())
ProviderRegistry.register(MockProvider())


def get_provider(task: str):
    """按任务取 provider；不可用自动回退 Mock。"""
    return ProviderRegistry.get_for_task(task)


def configured(task: str) -> bool:
    """当前任务是否配置了真实模型。"""
    p = ProviderRegistry.get_for_task(task)
    return p is not None and p.name != "mock"
