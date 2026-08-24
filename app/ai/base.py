"""模型提供者抽象：ModelProvider + ProviderRegistry + TASK_ROUTES。

模型分工（V1）：
- DeepSeek（deepseek-chat）→ 批量整合/翻译/概念（batch 任务）
- MiniMax（MiniMax-M2.5，中国端点）→ Agent 问答（agent 任务）
- Mock（内置）→ 无 Key 时的离线降级，保证 Demo/测试可跑
"""
from abc import ABC, abstractmethod

TASK_BATCH = "batch"    # 批量整合
TASK_AGENT = "agent"    # Agent 问答

# 任务 → 配置的 provider 名
TASK_ROUTES = {
    TASK_BATCH: "deepseek",
    TASK_AGENT: "minimax",
}


class ModelProvider(ABC):
    """模型提供者接口（OpenAI 兼容协议）。"""

    name: str = "base"

    @abstractmethod
    def chat(self, messages: list[dict], temperature: float = 0.7,
             max_tokens: int | None = None) -> str:
        """标准对话补全，返回文本。"""

    def chat_json(self, messages: list[dict], temperature: float = 0.2) -> dict:
        """对话并尽力解析 JSON 对象（容忍 ```json 围栏与前后杂文）。"""
        import json
        import re

        raw = self.chat(messages, temperature=temperature)
        text = raw.strip()
        fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
        if fence:
            text = fence.group(1).strip()
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]
        return json.loads(text)

    def is_available(self) -> bool:
        """是否已配置真实 Key（可用性）。"""
        return True


class ProviderRegistry:
    """提供者注册表（按 name 注册/查询）。"""

    _providers: dict[str, ModelProvider] = {}

    @classmethod
    def register(cls, provider: ModelProvider) -> None:
        cls._providers[provider.name] = provider

    @classmethod
    def get(cls, name: str) -> ModelProvider | None:
        return cls._providers.get(name)

    @classmethod
    def get_for_task(cls, task: str) -> ModelProvider:
        """按任务路由取 provider；不可用则回退 Mock（保证链路不中断）。"""
        name = TASK_ROUTES.get(task, "mock")
        p = cls._providers.get(name)
        if p and p.is_available():
            return p
        return cls._providers.get("mock")
