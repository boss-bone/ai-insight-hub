"""Agent 问答 API — 详情页侧边栏「问 Agent」"""
import json
import logging
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai.providers.router import get_provider
from app.config import load_config
from app.database import get_db
from app.models import News
from app.services.summarizer import load_prompt

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["agent"])


class AgentAsk(BaseModel):
    news_id: int
    question: str = Field(..., min_length=1, max_length=500)
    history: list[dict] = Field(default_factory=list, description="对话历史 [{role, content}]")


@router.post("/agent/ask")
async def agent_ask(payload: AgentAsk, session: Session = Depends(get_db)):
    news = session.get(News, payload.news_id)
    if not news or news.status != "published":
        raise HTTPException(404, "资讯不存在")

    # 无 Key 时给出友好降级，不报错
    cfg = load_config()
    provider_name = cfg["model"].get("agent_provider", "minimax")
    try:
        provider = get_provider("agent_chat")
    except RuntimeError as e:
        raise HTTPException(503, f"Agent 模型未就绪：{e}") from e

    content = _build_article_text(news)
    history = _format_history(payload.history)
    prompt = (
        load_prompt("agent.md")
        .replace("{title}", news.title)
        .replace("{content}", content)
        .replace("{history}", history)
        .replace("{question}", payload.question)
    )
    messages = [{"role": "user", "content": prompt}]
    try:
        answer = await provider.complete_with_retry(messages, retries=1, temperature=0.5, max_tokens=1200)
    except Exception as e:  # noqa: BLE001
        logger.warning("Agent 问答失败: %s", e)
        raise HTTPException(502, f"模型调用失败：{e}") from e

    return {"answer": answer, "provider": provider_name, "model": provider.model}


def _build_article_text(news: News) -> str:
    """把详情正文转纯文本（截断 2500 字），附带概念词表"""
    text = re.sub(r"<[^>]+>", " ", news.body or "")
    text = re.sub(r"\s+", " ", text).strip()
    terms = "；".join(c.term for c in news.concepts[:8])
    return f"{news.summary}\n\n{text[:2500]}\n\n文中关键概念：{terms}"


def _format_history(history: list[dict]) -> str:
    lines = []
    for h in history[-6:]:
        role = "用户" if h.get("role") == "user" else "助手"
        lines.append(f"{role}：{h.get('content', '')[:300]}")
    return "\n".join(lines) if lines else "（无）"
