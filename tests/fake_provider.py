"""测试用 FakeProvider：脚本化响应，避免真实 LLM 调用。"""


class FakeProvider:
    name = "fake"

    def __init__(self, overview=None, fail=False, answer="这是测试回答。"):
        self.overview = overview or {
            "title": "OpenAI 发布新推理模型",
            "category": "模型发布",
            "summary": "一段中文摘要。",
            "body": "## 背景\n正文内容。\n## 核心要点\n- 要点一",
            "diagram": "发布\n  │\n  ▼\n应用",
            "confidence": 0.9,
            "quality_score": 0.8,
            "concepts": [
                {"term": "推理模型", "en": "Reasoning Model",
                 "explanation": "解释内容", "analogy": "类比内容", "difficulty": "easy"},
            ],
        }
        self.fail = fail
        self.answer = answer

    def is_available(self) -> bool:
        return True

    def chat_json(self, messages, temperature=0.2) -> dict:
        if self.fail:
            raise RuntimeError("LLM 模拟故障")
        return self.overview

    def chat(self, messages, temperature=0.7, max_tokens=None) -> str:
        if self.fail:
            raise RuntimeError("LLM 模拟故障")
        return self.answer
