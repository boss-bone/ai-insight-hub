"""AI 处理：整合正文生成、概念术语提取、相关性过滤、Agent 问答。

所有 Prompt 见 backend/prompts.py，可在不修改代码的情况下调优。
"""
from __future__ import annotations

import json
import logging
from typing import Dict, List

from ..llm import get_client, is_mock
from ..llm.deepseek import parse_json_response
from ..prompts import (
    PROMPT_CONCEPT,
    PROMPT_INTEGRATE,
    PROMPT_QA,
    SYSTEM_INTEGRATE,
    SYSTEM_QA,
    format_sources_for_prompt,
)

logger = logging.getLogger("aih.processor")

MAX_CONTENT_LEN = 4000


def integrate_group(group: List[dict], cfg: dict) -> Dict[str, object] | None:
    """对同一事件的多来源条目生成整合解读。

    返回: {title, summary, category, relevance_score, content, terms}
    失败（模型调用错误）返回 None，由流水线降级处理。
    """
    client = get_client()
    try:
        user_msg = PROMPT_INTEGRATE.format(
            n=len(group),
            items=format_sources_for_prompt(group),
        )
        raw = client.chat(
            [
                {"role": "system", "content": SYSTEM_INTEGRATE},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=3000,
            json_mode=True,
        )
        data = parse_json_response(raw)
        terms = data.get("terms") or []
        # 术语字段兼容处理（如果模型输出缺字段，用默认）
        for t in terms:
            t.setdefault("abbreviation", t.get("abbreviation") or "")
            t.setdefault("analogy", "")
            t.setdefault("difficulty", "medium")
        return {
            "title": (data.get("title") or group[0]["title"])[:80],
            "summary": (data.get("summary") or "")[:200],
            "category": data.get("category") or "行业动态",
            "relevance_score": float(data.get("relevance_score", 0.9)),
            "content": (data.get("content") or "")[:MAX_CONTENT_LEN],
            "terms": terms[: cfg.get("max_terms", 8)],
        }
    except Exception as e:  # noqa: BLE001
        logger.warning("AI 整合失败，降级规则生成: %s", e)
        return _fallback_integrate(group, cfg)


def extract_terms(content: str, cfg: dict) -> List[dict]:
    """概念术语提取（独立调用，用于补全/刷新）。"""
    try:
        client = get_client()
        raw = client.chat(
            [
                {"role": "user", "content": PROMPT_CONCEPT.format(
                    article_content=content[:MAX_CONTENT_LEN])},
            ],
            temperature=0.2,
            max_tokens=1500,
            json_mode=True,
        )
        data = parse_json_response(raw)
        return data.get("terms", [])[: cfg.get("max_terms", 8)]
    except Exception as e:  # noqa: BLE001
        logger.warning("术语提取失败: %s", e)
        return []


def ask_question(title: str, content: str, question: str,
                 history: List[Dict[str, str]] | None = None) -> Dict[str, str]:
    """Agent 问答：基于当前资讯的多轮对话。"""
    client = get_client()
    messages = [{"role": "system", "content": SYSTEM_QA}]
    if history:
        messages.extend(history[-8:])  # 保留最近 8 轮
    user_content = PROMPT_QA.format(
        title=title,
        content=(content or "")[:MAX_CONTENT_LEN],
        question=question,
    )
    messages.append({"role": "user", "content": user_content})

    try:
        answer = client.chat(messages, temperature=0.4, max_tokens=1000)
        return {"role": "assistant", "content": answer}
    except Exception as e:  # noqa: BLE001
        logger.error("Agent 问答失败: %s", e)
        return {"role": "assistant",
                "content": f"抱歉，模型服务暂时不可用（{e}）。请稍后再试。"}


def _fallback_integrate(group: List[dict], cfg: dict) -> Dict[str, object]:
    """无模型/调用失败时的规则兜底（保证 Demo 可跑）。"""
    primary = group[0]
    others = group[1:]
    content = (
        "## 背景概述\n"
        f"本条资讯来自 **{primary.get('source_name', '未知来源')}**"
        + (f" 等 {len(group)} 个来源" if others else "")
        + "，AI 整合解读暂不可用（未配置模型 Key 或模型调用失败），以下为原文摘要。\n\n"
        "## 核心要点\n"
        f"- {primary.get('title', '')}\n"
        + ("".join(f"- 关联报道：{o.get('title', '')}\n" for o in others))
        + "\n## 技术细节\n- （接入模型后自动生成）\n\n"
        "## 影响分析\n- （接入模型后自动生成）"
    )
    summary = (primary.get("summary") or primary.get("title", ""))[:120]
    return {
        "title": primary.get("title", "")[:80],
        "summary": summary,
        "category": "行业动态",
        "relevance_score": 0.85,
        "content": content,
        "terms": [
            {"term": "大语言模型 (LLM)", "abbreviation": "LLM",
             "explanation": "用海量文本训练、能理解和生成自然语言的 AI 模型。",
             "analogy": "相当于读过全世界书籍的学霸。", "difficulty": "easy"},
        ],
    }


def is_relevant(title: str, summary: str, threshold: float = 0.6) -> bool:
    """相关性过滤：Mock 模式直接通过；真实模型模式由模型打分。"""
    if is_mock():
        return True
    try:
        client = get_client()
        raw = client.chat(
            [{"role": "user",
              "content": f"判断下面这条资讯是否与人工智能/机器学习相关。\n标题：{title}\n摘要：{summary[:300]}\n只输出 0-1 的小数："}],
            temperature=0, max_tokens=10,
        )
        score = float(raw.strip())
        return score >= threshold
    except Exception:  # noqa: BLE001
        return True  # 过滤失败时宁可保留
