"""pytest 全局配置：测试数据库隔离 + 公共 fixture。

★ 必须在导入 app 之前设置 DATABASE_URL（app.database 在导入时创建 engine）。
"""
import os
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="aihub-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"
os.environ["SCHEDULE_ENABLED"] = "false"   # 测试不开定时任务
os.environ["APP_ENV"] = "test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _ensure_db():
    init_db()
    yield


@pytest.fixture()
def db_session():
    """独立会话 + 干净表结构（每个测试前重建）。"""
    Base.metadata.drop_all(bind=engine)
    init_db()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client():
    """TestClient（触发 lifespan；调度器已禁用）。"""
    Base.metadata.drop_all(bind=engine)
    init_db()
    with TestClient(app) as c:
        yield c
