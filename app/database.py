"""SQLAlchemy engine/session/Base + init_db（幂等建表 + 轻量迁移）。"""
import sqlalchemy as sa
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# SQLite 单进程多线程访问需 check_same_thread=False；写密集场景开 WAL
_connect_args = (
    {"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args)

# expire_on_commit=False：跨 session 访问对象先重新查询（避免 DetachedInstanceError）
SessionLocal = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
)

Base = declarative_base()


def get_db():
    """FastAPI 依赖：请求级 session。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """幂等建表 + 轻量迁移（旧库平滑升级，不删数据）。"""
    from app import models  # noqa: F401  确保模型注册到 Base.metadata

    if settings.database_url.startswith("sqlite"):
        with engine.connect() as conn:
            conn.execute(sa.text("PRAGMA journal_mode=WAL"))
            conn.commit()
    Base.metadata.create_all(bind=engine)
    _migrate()


def _migrate() -> None:
    """幂等轻量迁移：PRAGMA 检查缺列 → ALTER TABLE ADD COLUMN。"""
    if not settings.database_url.startswith("sqlite"):
        return
    _sqlite_add_column("news", "source_urls", "TEXT")
    _sqlite_add_column("news", "quality_score", "FLOAT")
    _sqlite_add_column("update_log", "duration", "FLOAT")


def _sqlite_add_column(table: str, column: str, ddl_type: str) -> None:
    with engine.connect() as conn:
        cols = [row[1] for row in conn.execute(sa.text(f"PRAGMA table_info({table})"))]
        if column not in cols:
            conn.execute(sa.text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))
            conn.commit()
