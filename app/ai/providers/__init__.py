"""AI Provider 包 — 导入即注册"""
from app.ai.providers.deepseek import DeepSeekProvider
from app.ai.providers.minimax import MiniMaxProvider

__all__ = ["DeepSeekProvider", "MiniMaxProvider"]
