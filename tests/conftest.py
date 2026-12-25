import pytest
from sqlalchemy import BigInteger, Column, Integer, String, create_engine, event, func, select
from sqlalchemy.orm import sessionmaker

from src.db.base import Base
from src.db.models.data_change_log import DataChangeLog
from src.db.session import BaseDb


# SQLite 测试环境下，BigInteger 主键不会自动递增（MySQL 会）。
# 通过 before_insert 事件手动赋值 id，模拟自增行为。
@event.listens_for(DataChangeLog, "before_insert")
def _set_data_change_log_id(mapper, connection, target):
    if target.id is None:
        result = connection.execute(select(func.coalesce(func.max(DataChangeLog.id), 0)))
        target.id = result.scalar() + 1


class TestMovie(Base):
    """测试用模型，模拟 movies 表结构。"""

    __tablename__ = "test_movie"

    # 用 Integer 而非 BigInteger：SQLite 的 INTEGER PRIMARY KEY 才会自动递增
    id = Column(Integer, primary_key=True, autoincrement=True)
    douban_id = Column(BigInteger, nullable=False)
    title = Column(String(100))
    create_time = Column(BigInteger, default=0)
    update_time = Column(BigInteger, default=0)


@pytest.fixture
def engine():
    return create_engine("sqlite:///:memory:")


@pytest.fixture
def session(engine):
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()


@pytest.fixture
def db():
    """绕过 BaseDb 单例的 __new__，创建一个不连库的实例（用于测试纯逻辑方法）。"""
    return object.__new__(BaseDb)


@pytest.fixture
def test_movie_model():
    """返回测试模型类（避免测试文件直接 import conftest 导致重复定义）。"""
    return TestMovie
