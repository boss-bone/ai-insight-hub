"""Agent 问答 API：POST /api/agent/ask（MiniMax，TASK_ROUTES 路由）。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.providers.router import get_provider
from app.database import get_db
from app.models import News
from app.services.summarizer import load_prompt

router = APIRouter(prefix="/api/agent", tags=["agent"])

_AGENT_SYSTEM = load_prompt("agent")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    provider: str


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, db: Session = Depends(get_db)):
    if not req.question.strip():
        return AskResponse(answer="请输入问题后再提问。", provider="none")

    # 取最近 5 条资讯作为上下文
    recent = (
        db.query(News)
        .order_by(News.published_at.desc(), News.id.desc())
        .limit(5)
        .all()
    )
    context = "\n\n".join(
        f"[{n.category}] {n.title}\n{n.summary or ''}" for n in recent
    ) or "（站内暂无资讯，请基于你的常识回答）"

    system = _AGENT_SYSTEM.split("{question}")[0].replace("{context}", context)
    provider = get_provider("agent")
    answer = provider.chat(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": req.question.strip()},
        ],
        temperature=0.6,
        max_tokens=800,
    )
    return AskResponse(answer=answer, provider=provider.name)
