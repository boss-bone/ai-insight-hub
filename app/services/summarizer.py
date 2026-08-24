"""AI 整合模块 — 调用 overview prompt 生成 News + Concepts；无 Key 时降级本地提取"""
import asyncio
import json
import logging
import re
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.ai.providers.router import get_provider
from app.config import load_config, settings
from app.database import SessionLocal
from app.models import Concept, News

logger = logging.getLogger(__name__)

PROMPT_DIR = Path(__file__).resolve().parent.parent / "ai" / "prompts"

HOT_KEYWORDS = [
    "发布", "推出", "launch", "release", "开源", "open source", "突破",
    "重磅", "首个", "首款", "GPT", "Claude", "Gemini", "DeepSeek",
    "机器人", "humanoid", "embodied", "具身", "超人类", "超越",
]

# 来源类别 → 基础质量分
_CAT_SCORE = {"official": 90, "paper": 85, "robotics": 80, "chinese": 75, "media": 70}


def load_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def _build_input_content(group: list[dict]) -> str:
    """把多来源原始材料拼成 prompt 输入（标明来源，供可信度标注）"""
    cfg = load_config()
    src_names = {s["id"]: s["name"] for s in cfg["sources"]}
    parts = []
    for it in group:
        name = src_names.get(it["source_id"], it["source_id"])
        parts.append(f"【来源：{name}】\n标题：{it['title']}\n内容：{it['content'][:1200]}\n")
    return "\n\n".join(parts)


def _parse_json(raw: str) -> dict | None:
    """鲁棒解析模型输出：剥离 ```json 代码块，定位首个 JSON 对象"""
    if not raw:
        return None
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 兜底：截取第一个 { 到最后一个 }
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
    return None


async def summarize_group(group: list[dict]) -> News | None:
    """整合一组多来源条目为一条 News（独立 session，支持并发）"""
    session = SessionLocal()
    try:
        return await _summarize_group(session, group)
    finally:
        session.close()


async def _summarize_group(session: Session, group: list[dict]) -> News | None:
    input_content = _build_input_content(group)
    if settings.deepseek_api_key:
        try:
            provider = get_provider("summarize")
            prompt = load_prompt("overview.md").replace("{input_content}", input_content)
            messages = [
                {"role": "system", "content": prompt},
                {"role": "user", "content": input_content},
            ]
            raw = await provider.complete_with_retry(
                messages, retries=2, temperature=0.4, max_tokens=3000, json_mode=True,
            )
            data = _parse_json(raw)
            if data and data.get("title"):
                return create_news_from_overview(session, group, data)
            logger.warning("overview 输出缺 title，降级本地提取: %.80s", raw or "")
        except Exception as e:  # noqa: BLE001
            logger.warning("AI 整合失败，降级本地提取: %s", e)
    return create_news_fallback(session, group)


# ---------- 入库 ----------

def _earliest_published(group: list[dict]) -> datetime:
    times = [it.get("published") for it in group if it.get("published")]
    return min(times) if times else datetime.utcnow()


def _source_meta(group: list[dict]) -> tuple[list[str], list[str], list[str]]:
    """提取 (source_ids, source_names, source_urls)，三者索引一一对齐；
    同一 source 多篇时，URL 取该源在 group 中的第一篇原文链接。"""
    cfg = load_config()
    src_names = {s["id"]: s["name"] for s in cfg["sources"]}
    ids, names, urls = [], [], []
    for it in group:
        if it["source_id"] not in ids:
            ids.append(it["source_id"])
            names.append(src_names.get(it["source_id"], it["source_id"]))
            urls.append(it.get("url", "") or "")
    return ids, names, urls


def _is_hot(data: dict | None, group: list[dict]) -> bool:
    if data is None:
        return len(group) > 1
    title = (data.get("title") or "").lower()
    cat = data.get("category", "")
    if len(group) > 1 or cat in ("模型发布", "机器人/具身智能"):
        return True
    return any(k in title for k in HOT_KEYWORDS)


def _quality_score(group: list[dict], has_deep: bool) -> float:
    cfg = load_config()
    cat_scores = []
    for it in group:
        for s in cfg["sources"]:
            if s["id"] == it["source_id"]:
                cat_scores.append(_CAT_SCORE.get(s.get("category", "media"), 70))
                break
    base = min(cat_scores) if cat_scores else 70
    bonus = 5 if len(group) > 1 else 0
    bonus += 5 if has_deep else 0
    return min(100, base + bonus)


def create_news_from_overview(session: Session, group: list[dict], data: dict) -> News:
    """根据 overview JSON 建 News + Concepts（AI 与 seed 共用）"""
    src_ids, src_names, src_urls = _source_meta(group)
    body_html = _build_body_html(data)
    diagram = data.get("diagram") or {}
    confidence = data.get("confidence") or {}

    news = News(
        title=data.get("title", group[0]["title"])[:300],
        category=data.get("category", "综合"),
        summary=data.get("summary", "")[:500],
        body=body_html,
        diagram=json.dumps(diagram, ensure_ascii=False),
        confidence=json.dumps(confidence, ensure_ascii=False),
        source_ids=json.dumps(src_ids, ensure_ascii=False),
        source_names=json.dumps(src_names, ensure_ascii=False),
        source_urls=json.dumps(src_urls, ensure_ascii=False),
        multi_source=len(group) > 1,
        hot=_is_hot(data, group),
        quality_score=_quality_score(group, bool(diagram.get("steps"))),
        published_at=_earliest_published(group),
        status="published",
    )
    session.add(news)
    session.flush()

    for t in (data.get("terms") or [])[:10]:
        if not t.get("term"):
            continue
        session.add(Concept(
            news_id=news.id,
            term=t["term"],
            en=t.get("en", ""),
            explanation=t.get("explanation", ""),
            analogy=t.get("analogy", ""),
            difficulty=t.get("difficulty", "medium"),
        ))
    session.commit()
    return news


def _build_body_html(data: dict) -> str:
    """sections JSON → 详情页正文 HTML"""
    s = data.get("sections") or {}
    parts = []
    if s.get("overview"):
        parts.append(f"<h2>为什么值得关注</h2><p>{s['overview']}</p>")
    kps = s.get("key_points") or []
    if kps:
        parts.append("<h2>核心要点</h2><ul>" + "".join(f"<li>{k}</li>" for k in kps) + "</ul>")
    dd = s.get("deep_dive") or {}
    if dd.get("content"):
        parts.append(
            f'<div class="callout deep"><b>📖 展开讲解：{dd.get("concept", "核心概念")}</b>'
            f"<br>{dd['content']}</div>"
        )
    imp = s.get("impact") or {}
    impact_items = []
    if imp.get("users"):
        impact_items.append(f"<p><b>对用户：</b>{imp['users']}</p>")
    if imp.get("pm"):
        impact_items.append(f"<p><b>对产品经理：</b>{imp['pm']}</p>")
    if imp.get("industry"):
        impact_items.append(f"<p><b>对行业：</b>{imp['industry']}</p>")
    if impact_items:
        parts.append("<h2>影响解读</h2>" + "".join(impact_items))
    risks = s.get("risks") or []
    if risks:
        parts.append(
            '<div class="callout warn"><b>⚠️ 风险与局限</b><ul>'
            + "".join(f"<li>{r}</li>" for r in risks) + "</ul></div>"
        )
    return "".join(parts)


def create_news_fallback(session: Session, group: list[dict]) -> News:
    """本地降级提取：无 API Key 或 AI 失败时，从原始内容生成基础条目"""
    it = group[0]
    src_ids, src_names, src_urls = _source_meta(group)
    content = it.get("content", "") or it["title"]
    summary = re.sub(r"\s+", " ", content)[:180]

    body = (
        "<h2>为什么值得关注</h2>"
        f"<p>以下内容来自 {len(group)} 个信息源整合（本地提取模式，未接入大模型）：</p>"
        "<h2>原文要点</h2>"
        f"<p>{summary}</p>"
        f'<div class="callout warn"><b>⚠️ 说明</b><br>当前未配置 DEEPSEEK_API_KEY，'
        "本条为自动摘要降级产物。配置 API Key 后将由大模型生成深度解读。</div>"
    )
    news = News(
        title=it["title"][:300],
        category=_infer_category(group),
        summary=summary,
        body=body,
        diagram="{}",
        confidence=json.dumps({"multi_source": len(group) > 1, "notes": "本地提取模式"}, ensure_ascii=False),
        source_ids=json.dumps(src_ids, ensure_ascii=False),
        source_names=json.dumps(src_names, ensure_ascii=False),
        source_urls=json.dumps(src_urls, ensure_ascii=False),
        multi_source=len(group) > 1,
        hot=len(group) > 1,
        quality_score=_quality_score(group, False),
        published_at=_earliest_published(group),
        status="published",
    )
    session.add(news)
    session.commit()
    return news


def _infer_category(group: list[dict]) -> str:
    cfg = load_config()
    cats = []
    for it in group:
        for s in cfg["sources"]:
            if s["id"] == it["source_id"]:
                cats.append(s.get("category", ""))
                break
    if "robotics" in cats:
        return "机器人/具身智能"
    if "paper" in cats:
        return "论文前沿"
    if "official" in cats:
        return "模型发布"
    return "行业动态"
