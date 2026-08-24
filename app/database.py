"""数据库连接"""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# SQLite 需要 check_same_thread=False 支持 FastAPI 异步线程
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    echo=False,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI 依赖注入"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """建表（自动创建 data 目录）"""
    if settings.database_url.startswith("sqlite:///"):
        db_path = settings.database_url.replace("sqlite:///", "", 1)
        if db_path and not db_path.startswith(":"):
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    from app import models  # noqa: F401  确保模型注册
    Base.metadata.create_all(bind=engine)
    _run_light_migrations()


def _run_light_migrations():
    """幂等轻量迁移：为已存在的表补充新增列（SQLite 支持 ADD COLUMN）
    当前版本仅需给 news 表补 source_urls 列；老库平滑升级，不删数据。
    """
    if settings.database_url.startswith("sqlite://"):
        from sqlalchemy import inspect, text
        insp = inspect(engine)
        if "news" in insp.get_table_names():
            cols = {c["name"] for c in insp.get_columns("news")}
            if "source_urls" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE news ADD COLUMN source_urls TEXT DEFAULT '[]'"))
