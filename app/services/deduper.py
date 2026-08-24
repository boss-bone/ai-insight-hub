"""去重服务：URL 精确 + 标题相似度(≥threshold) 聚类。

已知问题（Step 5 调优项）：0.85 阈值下跨源同事件聚合率≈0，
可调低到 0.75-0.8 或 V2 开启语义去重（use_semantic）。
"""
import difflib
import re
from datetime import datetime

_NUM_RE = re.compile(r"\d")
_PUNCT_RE = re.compile(r"[^\w]+")  # \w 含中文与下划线


def normalize_title(title: str) -> str:
    """标题归一化：小写、数字→n、去标点空白。"""
    t = _NUM_RE.sub("n", (title or "").lower())
    return _PUNCT_RE.sub("", t)


def similarity(a: str, b: str) -> float:
    """归一化标题的相似度（0~1）。"""
    return difflib.SequenceMatcher(None, normalize_title(a), normalize_title(b)).ratio()


def group_items(items: list, threshold: float = 0.85, use_semantic: bool = False) -> list[list]:
    """聚类：URL 精确去重 + 标题相似度分组。

    items: RawItem 列表（含 .title/.url/.published）
    返回: 组列表，每组为一个 RawItem 列表（同组视为同一事件）。
    """
    # 1) URL 精确去重（保序）
    seen_urls: set[str] = set()
    uniq: list = []
    for it in items:
        if it.url in seen_urls:
            continue
        seen_urls.add(it.url)
        uniq.append(it)

    # 2) 按发布时间排序（None 排最后），保证组内顺序稳定
    uniq.sort(key=lambda x: (x.published is None, x.published or datetime.min, x.id or 0))

    # 3) 贪心聚类：与组代表标题比较
    groups: list[list] = []
    for it in uniq:
        norm = normalize_title(it.title)
        placed = False
        for g in groups:
            rep = normalize_title(g[0].title)
            if similarity(norm, rep) >= threshold:
                g.append(it)
                placed = True
                break
        if not placed:
            groups.append([it])
    return groups


def group_dicts(entries: list[dict], threshold: float = 0.85,
                use_semantic: bool = False) -> list[list[dict]]:
    """dict 形态（测试/脚本用）：键 title/url/published。"""
    class _Dummy:
        def __init__(self, d, idx):
            self.title = d.get("title", "")
            self.url = d.get("url", "")
            self.published = d.get("published")
            self.id = idx
            self._d = d

        def __getattr__(self, k):
            return self._d.get(k)

    dummies = [_Dummy(e, i) for i, e in enumerate(entries)]
    groups = group_items(dummies, threshold=threshold, use_semantic=use_semantic)
    return [[d._d for d in g] for g in groups]
