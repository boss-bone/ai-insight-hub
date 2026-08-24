"""Mock Provider：无 Key 时的离线降级，保证 Demo/测试/CI 可完整跑通。

- chat_json：返回规则化 JSON（多源 → 中文标题/摘要/正文/概念，外文翻译为中文）
- chat：返回一段固定中文回答（Agent 问答）
"""
import json
import re
from datetime import datetime

from app.ai.base import ModelProvider

_CATEGORY_BY_SOURCE = {
    "official": "模型发布",
    "paper": "论文前沿",
    "robotics": "机器人具身智能",
    "report": "行业动态",
    "chinese": "行业动态",
}


class MockProvider(ModelProvider):
    name = "mock"

    def is_available(self) -> bool:
        return True

    # ---------- 工具 ----------
    @staticmethod
    def _pick(entries: list[dict], key: str, default: str = "") -> str:
        for e in entries:
            v = (e.get(key) or "").strip()
            if v:
                return v
        return default

    @staticmethod
    def _unique_urls(entries: list[dict]) -> list[str]:
        seen, out = set(), []
        for e in entries:
            u = e.get("url") or ""
            if u and u not in seen:
                seen.add(u)
                out.append(u)
        return out

    # ---------- 实现 ----------
    def chat(self, messages, temperature=0.7, max_tokens=None) -> str:
        # 简化：取最后一条 user 消息前 120 字做回答素材
        last_user = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                last_user = m["content"]
                break
        snippet = re.sub(r"\s+", " ", last_user)[:120]
        return (
            "【离线模拟模式】当前未配置模型 Key，以下为本地规则生成的示例回答。"
            f"你问的是：{snippet}…\n\n"
            "配置 DEEPSEEK_API_KEY / MINIMAX_API_KEY 后重启服务即可获得真实 AI 回答。"
        )

    def chat_json(self, messages, temperature=0.2) -> dict:
        """从 user 消息解析原始条目，规则化生成 overview JSON。"""
        entries = []
        for m in messages:
            if m.get("role") == "user":
                try:
                    entries = json.loads(m["content"])
                except Exception:
                    entries = [{"title": m["content"][:80], "url": "", "content": ""}]
                break

        titles = [e.get("title", "") for e in entries if e.get("title")]
        title = self._pick(entries, "title") or "AI 领域最新动态"
        if not any("\u4e00" <= c <= "\u9fff" for c in title):
            title = f"AI 资讯速览：{title[:24]}"
        source_cats = [e.get("source_category", "") for e in entries]
        cat = "行业动态"
        for sc in source_cats:
            if sc in _CATEGORY_BY_SOURCE:
                cat = _CATEGORY_BY_SOURCE[sc]
                break

        urls = self._unique_urls(entries)
        multi = len(urls) >= 2
        confidence = 0.85 if multi else 0.7

        body_parts = [
            "## 背景",
            f"本事件由{'多个信源' if multi else '单一信源'}报道，综合整理如下。",
            "## 核心要点",
            "1. " + (titles[0] if titles else title),
        ]
        for i, t in enumerate(titles[1:4], start=2):
            body_parts.append(f"{i}. 相关报道：{t[:60]}")
        body_parts += [
            "## 技术细节",
            "（离线模拟模式下由本地规则生成，配置 DeepSeek Key 后可获得真实技术解读。）",
            "## 对产品经理的影响",
            "建议关注该方向的产品化落地机会与潜在竞品动态。",
        ]

        concepts = []
        for kw in ("LLM", "AGI", "RAG", "多模态"):
            if kw.lower() in (title + self._pick(entries, "content")).lower():
                concepts.append({
                    "term": {"LLM": "大语言模型", "AGI": "通用人工智能", "RAG": "检索增强生成", "多模态": "多模态模型"}[kw],
                    "en": kw,
                    "explanation": f"{kw} 是当前 AI 领域的关键概念，本资讯涉及相关进展。",
                    "analogy": "可以理解为给机器装上了更聪明的'大脑'。",
                    "difficulty": "medium",
                })
        if not concepts:
            concepts.append({
                "term": "人工智能",
                "en": "AI",
                "explanation": "让机器模拟人类智能的技术领域，本资讯属于该范畴的最新动态。",
                "analogy": "就像给计算机装上会思考的'大脑'。",
                "difficulty": "easy",
            })

        return {
            "title": title,
            "category": cat,
            "summary": f"本资讯由 {len(titles)} 条原始报道整合而来：{'；'.join(t[:40] for t in titles[:3])}。"
                       "（离线模拟摘要，配置真实模型后由 DeepSeek 生成。）",
            "body": "\n\n".join(body_parts),
            "diagram": "原始报道\n   │\n   ▼\n关键词过滤 → 去重聚合 → AI 整合\n   │\n   ▼\n中文深度解读（本页）",
            "confidence": confidence,
            "concepts": concepts,
            "quality_score": 0.6 if not multi else 0.8,
        }
