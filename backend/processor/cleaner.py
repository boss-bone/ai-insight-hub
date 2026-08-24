"""数据清洗：去 HTML、去广告噪声、规范化标题。"""
from __future__ import annotations

import re
from typing import Dict, List

# 噪声模式（广告/无关内容）
NOISE_PATTERNS = [
    r"(?i)sponsored\b",
    r"(?i)advertisement",
    r"(?i)paid partner",
    r"(?i)promoted content",
    r"(?i)点击.?领取",
    r"(?i)限时.?优惠",
    r"(?i)免费.?领取",
    r"(?i)扫码.?关注",
]

TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", text)
    text = TAG_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def remove_noise(text: str) -> str:
    for pat in NOISE_PATTERNS:
        text = re.sub(pat, "", text)
    return re.sub(r"\s{2,}", " ", text).strip()


def normalize_title(title: str) -> str:
    """标题归一化：用于去重比较。"""
    t = title.lower()
    t = re.sub(r"[^\w\u4e00-\u9fff]+", "", t)  # 去标点符号
    t = re.sub(r"\d+", "N", t)                 # 数字归一
    return t.strip()


def clean_item(item: dict) -> dict:
    """清洗单条原始条目。"""
    item["title"] = remove_noise(strip_html(item.get("title", "")))
    item["summary"] = remove_noise(strip_html(item.get("summary", "")))[:800]
    if item.get("content"):
        item["content"] = remove_noise(strip_html(item["content"]))[:3000]
    return item


def clean_items(items: List[dict]) -> List[dict]:
    return [clean_item(i) for i in items if i.get("title")]
