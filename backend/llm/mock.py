"""离线模拟模式：未配置 API Key 时使用规则引擎生成内容，保证平台可离线运行演示。"""
from __future__ import annotations

import re
from typing import Dict, List

from .base import LLMClient

# 常见 AI 术语库：无模型时的概念解释兜底
TERM_LIBRARY: Dict[str, dict] = {
    "LLM": {"term": "大语言模型 (LLM)", "abbreviation": "LLM",
            "explanation": "用海量文本训练、能理解和生成自然语言的 AI 模型。",
            "analogy": "相当于读过全世界书籍的学霸，你说什么它都能接话。",
            "difficulty": "easy"},
    "Transformer": {"term": "Transformer", "abbreviation": "Transformer",
                    "explanation": "目前几乎所有大模型的基础架构，靠注意力机制并行处理文本。",
                    "analogy": "像一目十行的读者，能同时关注句子所有位置，抓重点效率极高。",
                    "difficulty": "medium"},
    "AGI": {"term": "通用人工智能 (AGI)", "abbreviation": "AGI",
            "explanation": "能在各种任务上达到甚至超过人类水平的 AI。",
            "analogy": "AI 界的'通才'，目前还是科幻级目标。",
            "difficulty": "easy"},
    "RAG": {"term": "检索增强生成 (RAG)", "abbreviation": "RAG",
            "explanation": "让模型先查资料库再作答的技术，减少胡说八道。",
            "analogy": "考试先翻书再答题，比闭卷更靠谱。",
            "difficulty": "medium"},
    "LoRA": {"term": "低秩适配 (LoRA)", "abbreviation": "LoRA",
             "explanation": "一种轻量微调方法，只训练一小部分参数即可定制模型。",
             "analogy": "给现成模型贴几张'便利贴'定制行为，不用重写整本书。",
             "difficulty": "hard"},
    "RLHF": {"term": "人类反馈强化学习 (RLHF)", "abbreviation": "RLHF",
             "explanation": "用人类打分来引导 AI 学会符合人类偏好的回答。",
             "analogy": "AI 教练按'好评率'给模型发奖励，教它做人喜欢的答案。",
             "difficulty": "hard"},
    "AGENTS": {"term": "智能体 (Agent)", "abbreviation": "Agent",
               "explanation": "能自主规划、调用工具、完成多步骤任务的 AI 程序。",
               "analogy": "不是只动嘴的顾问，而是能自己跑腿办事的实习生。",
               "difficulty": "easy"},
    "MULTIMODAL": {"term": "多模态 (Multimodal)", "abbreviation": "Multimodal",
                   "explanation": "模型能同时理解文字、图片、音频、视频等多种信息。",
                   "analogy": "从'只看得懂文字'升级到'看得懂电影'。",
                   "difficulty": "easy"},
    "TOKEN": {"term": "Token", "abbreviation": "Token",
              "explanation": "模型处理文本的最小单位，大致相当于一个词或半个词。",
              "analogy": "AI 计价的'字数'，API 按这个收费。",
              "difficulty": "easy"},
    "PROMPT": {"term": "提示词 (Prompt)", "abbreviation": "Prompt",
               "explanation": "用户输入给模型的指令或问题文本。",
               "analogy": "你给 AI 下达的任务单，写清楚它才能干好活。",
               "difficulty": "easy"},
    "FINE-TUNING": {"term": "微调 (Fine-tuning)", "abbreviation": "Fine-tuning",
                    "explanation": "在预训练模型基础上用特定数据继续训练，适配专门场景。",
                    "analogy": "通用毕业生入职后参加岗位培训，成为专家。",
                    "difficulty": "medium"},
    "INFERENCE": {"term": "推理 (Inference)", "abbreviation": "Inference",
                  "explanation": "模型根据输入生成输出的过程，即'跑模型'。",
                  "analogy": "AI 答题的那几秒——与'训练'（学习）相对。",
                  "difficulty": "easy"},
}


class MockClient(LLMClient):
    """无 API Key 时的降级实现，用规则生成结构化内容。"""

    name = "mock"

    def __init__(self):
        self.warning = "未配置 DEEPSEEK_API_KEY，当前为离线模拟模式（Mock）。配置 Key 后自动切换为真实模型。"

    def chat(self, messages: List[Dict[str, str]], *,
             temperature: float = 0.3, max_tokens: int = 2048,
             json_mode: bool = False) -> str:
        """返回规则生成的 JSON 内容（对 integrate / concept / qa 三类任务给不同兜底）。"""
        content = ""
        for m in messages:
            if m["role"] == "user":
                content = m["content"]
                break
        return self._mock_response(content)

    def _mock_response(self, content: str) -> str:
        if "原始资讯" in content or "来源" in content and "category" in content:
            return self._mock_integrate(content)
        if "专业术语" in content or "通俗解释" in content:
            return self._mock_terms(content)
        return self._mock_qa(content)

    # ---- 兜底：AI 整合 ----
    def _mock_integrate(self, content: str) -> str:
        import json
        title_match = re.search(r"标题：(.+)", content)
        title = title_match.group(1).strip()[:40] if title_match else "AI 行业资讯整合"
        body = (
            "## 背景概述\n"
            "本条资讯由多来源采集自动整合生成（当前为离线模拟模式，配置 "
            "DEEPSEEK_API_KEY 后由大模型深度解读）。\n\n"
            "## 核心要点\n"
            f"- **{title}**\n"
            "- 具体技术细节与影响分析需配置模型 API Key 后生成。\n\n"
            "## 技术细节\n"
            "- （待模型接入后生成）\n\n"
            "## 影响分析\n"
            "- 对产品经理：可关注后续完整解读。\n"
            "- （推测）接入真实模型后，本条将包含背景、要点、细节、影响四段式深度分析。"
        )
        return json.dumps({
            "title": title,
            "summary": f"{title}（离线模拟摘要，配置 API Key 后由 AI 生成）",
            "category": "行业动态",
            "relevance_score": 0.9,
            "content": body,
            "terms": self._default_terms(),
        }, ensure_ascii=False)

    # ---- 兜底：概念解释 ----
    def _mock_terms(self, content: str) -> str:
        import json
        terms = self._default_terms()
        return json.dumps({"terms": terms}, ensure_ascii=False)

    def _default_terms(self) -> list:
        return [
            {"term": v["term"], "abbreviation": v["abbreviation"],
             "explanation": v["explanation"], "analogy": v["analogy"],
             "difficulty": v["difficulty"]}
            for v in list(TERM_LIBRARY.values())[:6]
        ]

    # ---- 兜底：Agent 问答 ----
    def _mock_qa(self, content: str) -> str:
        question_match = re.search(r"用户问题：(.*?)(?:\n|$)", content)
        q = question_match.group(1).strip() if question_match else ""
        return (
            f"这是离线模拟模式的回答（未配置模型 API Key）。\n\n"
            f"关于「{q}」：当前为演示数据，接入 DEEPSEEK_API_KEY 后，"
            "我会基于文章内容为你做通俗解读，并结合产品视角分析影响。\n\n"
            "💡 继续追问：配置 API Key 后，你可以问'这件事对做 SaaS 产品有什么启发？'"
            "'核心技术的门槛在哪里？'"
        )
