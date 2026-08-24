"""LLM 模型适配器：抽象基类 + 工厂。

V1 接入 DeepSeek（OpenAI 兼容 API）；保留抽象接口，V2 可平滑扩展
Kimi K3、DeepSeek Pro / Flash 多模型路由。
"""
from __future__ import annotations

import abc
from typing import Dict, List


class LLMClient(abc.ABC):
    """模型客户端抽象接口。"""

    name: str = "base"

    @abc.abstractmethod
    def chat(self, messages: List[Dict[str, str]], *,
             temperature: float = 0.3, max_tokens: int = 2048,
             json_mode: bool = False) -> str:
        """调用模型，返回文本回复。messages: [{"role": "user"|"assistant"|"system", "content": ...}]"""

    def health_check(self) -> bool:
        return True
