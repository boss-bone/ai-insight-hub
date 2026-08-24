"""去重模块 — URL 精确去重 + 标题相似度分组（同一事件的多来源报道归为一组）"""
import difflib
import logging
import re

from app.config import load_config
from app.models import News

logger = logging.getLogger(__name__)


def _norm_title(t: str) -> str:
    """标题归一化：小写 + 去标点空白，提升相似度判定的鲁棒性"""
    t = t.lower()
    t = re.sub(r"[\s\-_—–·:：,，.。!！?？()（）\[\]【】<>《》\"'“”‘’|/\\~～*＊+]+", "", t)
    return t


def title_similarity(a: str, b: str) -> float:
    na, nb = _norm_title(a), _norm_title(b)
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def _source_priority(cfg: dict, source_id: str) -> int:
    """来源优先级（用于组内排序、去重时保留高质量来源）：官方/论文 > 机器人 > 中文 > 媒体"""
    order = {"official": 0, "paper": 1, "robotics": 2, "chinese": 3, "media": 4}
    for s in cfg["sources"]:
        if s["id"] == source_id:
            return order.get(s.get("category", "media"), 4)
    return 4


def group_items(raw_items: list[dict], existing_news_titles: set[str] | None = None) -> list[list[dict]]:
    """
    把原始条目分组为「同一事件的多来源报道组」。

    - 与已有 News 标题高度相似（≥阈值）的组直接丢弃，避免重复入库
    - URL 相同 → 同组
    - 标题相似度 ≥ 阈值 → 同组

    返回 groups: [[item, ...], ...]，每组代表一条将生成的资讯。
    """
    cfg = load_config()
    threshold = cfg["dedup"].get("title_similarity_threshold", 0.85)
    existing = existing_news_titles or set()

    items = []
    for it in raw_items:
        # 与历史标题重复的丢弃
        if existing and any(title_similarity(it["title"], t) >= threshold for t in existing):
            continue
        items.append(it)
    if not items:
        return []

    groups: list[list[dict]] = []
    for item in items:
        matched = None
        for g in groups:
            rep = g[0]
            if rep["url"] == item["url"] or title_similarity(rep["title"], item["title"]) >= threshold:
                matched = g
                break
        if matched is None:
            groups.append([item])
        else:
            matched.append(item)

    # 组内排序：高质量来源在前，标题长的作代表
    for g in groups:
        g.sort(key=lambda it: (_source_priority(cfg, it["source_id"]), -len(it["title"])))
    return groups


def load_existing_news_titles(session) -> set[str]:
    """已有已发布 News 的标题集合（避免重复入库）"""
    rows = session.query(News.title).filter(News.status == "published").all()
    return {r[0] for r in rows}
