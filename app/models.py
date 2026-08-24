"""SQLAlchemy ORM 模型：News / Source / Concept / UpdateLog / RawItem。"""
from datetime import datetime

from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, Text)

from app.database import Base


def utcnow() -> datetime:
    """统一用 naive UTC 时间戳（读取时转本地时区展示）。"""
    return datetime.utcnow()


class News(Base):
    """资讯主表（AI 整合后的最终产物）。"""
    __tablename__ = "news"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    category = Column(String(50), default="行业动态", index=True)
    summary = Column(Text, default="")
    body = Column(Text, default="")
    diagram = Column(Text, default="")            # 逻辑图（文本形式）
    confidence = Column(Float, default=0.0)       # 可信度 0~1
    source_ids = Column(Text, default="[]")       # JSON 数组
    source_names = Column(Text, default="[]")     # JSON 数组
    source_urls = Column(Text, default="[]")      # JSON 数组（8-17 迁移新增列）
    multi_source = Column(Boolean, default=False)  # 是否多源整合
    quality_score = Column(Float, default=0.0)    # 质量分 0~1
    published_at = Column(DateTime, default=utcnow, index=True)
    created_at = Column(DateTime, default=utcnow)

    concepts = None  # 由 relationship 在需要时附加（此处保持轻量）


class Concept(Base):
    """概念解释（每篇资讯 3-8 个术语）。"""
    __tablename__ = "concepts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    news_id = Column(Integer, ForeignKey("news.id", ondelete="CASCADE"), index=True)
    term = Column(String(200), nullable=False)
    en = Column(String(200), default="")
    explanation = Column(Text, default="")
    analogy = Column(Text, default="")
    difficulty = Column(String(20), default="medium")  # easy / medium / hard


class Source(Base):
    """数据源状态表（与 config.json 对齐，记录抓取状态）。"""
    __tablename__ = "sources"

    id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    type = Column(String(20), default="rss")       # rss / pdf
    url = Column(Text, default="")
    category = Column(String(50), default="")
    enabled = Column(Boolean, default=True)
    last_fetch = Column(DateTime, nullable=True)


class UpdateLog(Base):
    """更新任务日志（采集→去重→整合→入库全程）。"""
    __tablename__ = "update_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), unique=True, index=True, nullable=False)
    trigger = Column(String(20), default="manual")  # manual / schedule
    status = Column(String(20), default="running")  # running/pending/done/failed
    progress = Column(Integer, default=0)            # 0~100
    stage = Column(String(50), default="pending")    # 当前阶段
    stats = Column(Text, default="{}")               # JSON 统计
    duration = Column(Float, nullable=True)          # 秒
    created_at = Column(DateTime, default=utcnow)
    finished_at = Column(DateTime, nullable=True)


class RawItem(Base):
    """原始抓取条目（调试/追溯用）。"""
    __tablename__ = "raw_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), index=True, default="")
    source_id = Column(String(50), index=True, default="")
    title = Column(String(500), default="")
    url = Column(String(1000), unique=True, nullable=False)
    content = Column(Text, default="")
    published = Column(DateTime, nullable=True)
    fetched_at = Column(DateTime, default=utcnow)
