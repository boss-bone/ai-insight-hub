"""语义去重：标题 n-gram Jaccard + 文本相似度，超过阈值判定为同一事件并合并多源。"""
from __future__ import annotations

from difflib import SequenceMatcher
from typing import Dict, List, Tuple

from .cleaner import normalize_title

# 同义/等价词替换，提升跨语言去重效果（英文 vs 中文标题）
SYNONYM_MAP = {
    "openai": "openai", "gpt": "gpt", "deepseek": "deepseek",
    "google": "google", "microsoft": "microsoft", "meta": "meta",
    "ai": "ai", "人工智能": "ai", "大模型": "llm", "llm": "llm",
    "机器学习": "ml", "machine learning": "ml",
}


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _ngrams(text: str, n: int = 3) -> set:
    if len(text) < n:
        return {text}
    return {text[i:i + n] for i in range(len(text) - n + 1)}


def title_similarity(title_a: str, title_b: str) -> float:
    """标题相似度：n-gram Jaccard 与字符比率取加权。"""
    a, b = normalize_title(title_a), normalize_title(title_b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    j = _jaccard(_ngrams(a), _ngrams(b))
    r = SequenceMatcher(None, a, b).ratio()
    return max(j, r)


def content_similarity(summary_a: str, summary_b: str) -> float:
    """摘要相似度：字符级比率。"""
    a, b = summary_a[:200], summary_b[:200]
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def is_duplicate(a: dict, b: dict, threshold: float = 0.85) -> bool:
    """判断两条原始条目是否属于同一事件。"""
    t = title_similarity(a.get("title", ""), b.get("title", ""))
    if t >= threshold:
        return True
    # 标题相似度中等时结合摘要判断
    if t >= threshold * 0.6:
        s = content_similarity(a.get("summary", ""), b.get("summary", ""))
        return (t + s) / 2 >= threshold
    return False


def deduplicate(items: List[dict], threshold: float = 0.85) -> List[List[dict]]:
    """把原始条目按'同一事件'分组，返回分组列表（每组含 1+ 条来源）。"""
    groups: List[List[dict]] = []
    for item in items:
        placed = False
        for g in groups:
            if is_duplicate(g[0], item, threshold):
                # 检查是否与组内任意一条高度重复
                if any(is_duplicate(existing, item, threshold) for existing in g):
                    g.append(item)
                    placed = True
                    break
        if not placed:
            groups.append([item])
    return groups
