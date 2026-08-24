"""ORM 模型"""
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Float, ForeignKey,
)
from sqlalchemy.orm import relationship

from app.database import Base


class News(Base):
    """资讯主表"""
    __tablename__ = "news"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(300), nullable=False)
    category = Column(String(50), default="综合")
    summary = Column(Text, default="")
    body = Column(Text, default="")          # AI 整合正文 (HTML)
    diagram = Column(Text, default="")       # 逻辑图 JSON
    confidence = Column(Text, default="{}")  # 可信度标注 JSON {multi_source, notes}
    source_ids = Column(Text, default="[]")   # JSON: [source_id,...]
    source_names = Column(Text, default="[]") # JSON: [source_name,...]（与 source_ids 索引对齐）
    source_urls = Column(Text, default="[]")  # JSON: [原文URL,...]（与 source_ids 索引对齐，可为空串）
    multi_source = Column(Boolean, default=False)
    hot = Column(Boolean, default=False)
    quality_score = Column(Float, default=0)
    published_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    status = Column(String(20), default="published")  # raw/published/needs_review

    concepts = relationship("Concept", back_populates="news", cascade="all, delete-orphan")


class Source(Base):
    """数据源表"""
    __tablename__ = "sources"

    id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    type = Column(String(20), default="rss")
    url = Column(String(500), default="")
    category = Column(String(50), default="media")
    enabled = Column(Boolean, default=True)
    last_fetch = Column(DateTime, nullable=True)
    fetch_ok = Column(Boolean, default=True)
    fail_count = Column(Integer, default=0)


class Concept(Base):
    """概念解释表"""
    __tablename__ = "concepts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    news_id = Column(Integer, ForeignKey("news.id"), nullable=False)
    term = Column(String(100), nullable=False)
    en = Column(String(100), default="")
    explanation = Column(Text, default="")
    analogy = Column(Text, default="")
    difficulty = Column(String(20), default="medium")

    news = relationship("News", back_populates="concepts")


class UpdateLog(Base):
    """更新任务日志"""
    __tablename__ = "update_log"

    job_id = Column(String(50), primary_key=True)
    trigger = Column(String(20), default="scheduled")  # scheduled/manual
    status = Column(String(20), default="pending")     # pending/running/done/failed
    progress = Column(Integer, default=0)
    stage = Column(String(50), default="")
    stats = Column(Text, default="{}")                 # JSON 统计
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    duration_sec = Column(Integer, default=0)


class RawItem(Base):
    """原始抓取记录（调试用）"""
    __tablename__ = "raw_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(50), default="")
    source_id = Column(String(50), default="")
    title = Column(String(300), default="")
    url = Column(String(500), unique=True)
    content = Column(Text, default="")
    fetched_at = Column(DateTime, default=datetime.utcnow)
