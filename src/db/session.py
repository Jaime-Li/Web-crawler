from __future__ import annotations

import functools
import time
from contextlib import contextmanager
from enum import Enum
from typing import Any, Optional

from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from src.core.settings import settings
from src.db.models.data_change_log import DataChangeLog
from src.utils.logger import get_logger

logger = get_logger("douban.db")

# MySQL 错误码：1213 死锁 / 1205 锁等待超时
DEADLOCK_RETRY_CODES = (1213, 1205)
# MySQL 错误码：1062 唯一键冲突
DUPLICATE_CODE = 1062


def build_db_url() -> str:
    """拼接 MySQL 连接串（session 与 alembic env.py 共用）。"""
    return (
        f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
        f"@{settings.db_host}:{settings.db_port}/{settings.db_name}"
        f"?charset={settings.db_charset}"
    )


def is_deadlock_error(exc: Exception) -> bool:
    """判断是否为 MySQL 死锁(1213)或锁等待超时(1205)。"""
    if isinstance(exc, OperationalError):
        orig = getattr(exc, "orig", None)
        args = getattr(orig, "args", None)
        if args:
            return args[0] in DEADLOCK_RETRY_CODES
    return False


def is_duplicate_error(exc: Exception) -> bool:
    """判断是否为 MySQL 唯一键冲突(1062)。"""
    if isinstance(exc, IntegrityError):
        orig = getattr(exc, "orig", None)
        args = getattr(orig, "args", None)
        if args:
            return args[0] == DUPLICATE_CODE
    return False


def retry_on_deadlock(max_retries: int = 3, delay: float = 2.0):
    """装饰器：对死锁/锁等待/唯一键冲突自动重试整个事务方法。"""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if not (is_deadlock_error(e) or is_duplicate_error(e)):
                        raise
                    if attempt < max_retries - 1:
                        logger.warning(
                            "检测到死锁/锁等待/唯一键冲突，重试 (%d/%d): %s",
                            attempt + 1, max_retries - 1, e,
                        )
                        time.sleep(delay)
                        continue
                    logger.error("死锁重试 %d 次后仍失败: %s", max_retries, e)
                    raise

        return wrapper

    return decorator


class BaseDb:
    """单例数据库管理器。

    每个进程内只有一个实例（一个 engine + 一个连接池），
    多个脚本（多个进程）各自独立。提供 session、字段对比和 upsert 能力。
    """

    _instance: Optional["BaseDb"] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_db()
        return cls._instance

    def _init_db(self) -> None:
        self.engine = create_engine(
            build_db_url(),
            pool_size=5,
            max_overflow=10,
            pool_recycle=3600,
            pool_timeout=30,
            pool_pre_ping=True,
            echo=False,
        )
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )

    def get_session(self):
        return self.SessionLocal()

    @contextmanager
    def session_scope(self):
        """事务性 session 上下文：正常结束 commit，异常 rollback，最后 close。"""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # ---- 字段对比 ----
    def compare_changes(
        self,
        db_obj,
        incoming_data: dict,
        ignore_fields: set | None = None,
        protect_rules: dict | None = None,
    ) -> dict:
        """对比数据库对象与传入数据，返回变化字段。

        :param db_obj: 数据库对象
        :param incoming_data: 待更新数据
        :param ignore_fields: 不参与对比的字段集合
        :param protect_rules: 字段保护规则 dict，回调返回 False 则不更新该字段
        :return: {字段名: (旧值, 新值)}
        """
        ignore_fields = ignore_fields or set()
        protect_rules = protect_rules or {}

        changed = {}
        for key, new_val in incoming_data.items():
            if key in ignore_fields:
                continue
            if not hasattr(db_obj, key):
                continue

            old_val = getattr(db_obj, key, None)

            # 类型统一：数据库是数值，传入是数字字符串
            if isinstance(old_val, (int, float)) and isinstance(new_val, str) and new_val.isdigit():
                new_val = type(old_val)(new_val)

            # 字段保护规则
            if key in protect_rules:
                try:
                    allow_update = protect_rules[key](old_val, new_val)
                except Exception as e:
                    logger.warning("[compare_changes] protect_rules 对字段 %s 执行出错: %s", key, e)
                    allow_update = True
                if not allow_update:
                    continue

            if old_val != new_val:
                changed[key] = (old_val, new_val)

        return changed

    # ---- 变更日志 ----
    @staticmethod
    def _serialize(value):
        """把值转成 JSON 兼容形式（非 JSON 类型转字符串）。"""
        if value is None or isinstance(value, (str, int, float, bool, dict, list)):
            return value
        return str(value)

    def record_change_log(self, session, table_name: str, record_id, changes: dict) -> None:
        """记录一次更新的变更日志（与业务 update 同一事务）。

        :param session: 当前事务的 session
        :param table_name: 表名
        :param record_id: 记录主键 id
        :param changes: {字段名: (旧值, 新值)}
        """
        old_data = {}
        new_data = {}
        for field, (old_val, new_val) in changes.items():
            old_data[field] = self._serialize(old_val)
            new_data[field] = self._serialize(new_val)

        session.add(DataChangeLog(
            table_name=table_name,
            record_id=record_id,
            old_data=old_data,
            new_data=new_data,
            changed_at=int(time.time()),
        ))

    # ---- 单条 upsert ----
    def smart_update(
        self,
        session,
        model_class,
        data: dict,
        pk_field: str = "id",
        ignore_fields: set | None = None,
        before_insert: callable | None = None,
    ) -> bool:
        """智能更新/插入。

        存在 → 对比字段，有变更则更新（自动刷新 update_time）；
        不存在 → 插入（自动填 create_time/update_time）；
        无变更 → 不操作返回 False。

        :return: 是否执行了插入/更新
        """
        try:
            pk_value = data.get(pk_field)
            existing = None
            if pk_value:
                existing = (
                    session.query(model_class)
                    .filter(getattr(model_class, pk_field) == pk_value)
                    .first()
                )

            now_ts = int(time.time())
            # 过滤出模型中真实存在的字段
            incoming = {k: v for k, v in data.items() if hasattr(model_class, k)}
            # Enum 统一转为 value
            incoming = {k: (v.value if isinstance(v, Enum) else v) for k, v in incoming.items()}

            if existing:
                default_ignore = {pk_field, "create_time", "update_time", "time_created"}
                if ignore_fields:
                    default_ignore.update(ignore_fields)

                changed = self.compare_changes(existing, incoming, ignore_fields=default_ignore)

                if changed:
                    update_payload = incoming.copy()
                    if hasattr(model_class, "update_time"):
                        update_payload["update_time"] = now_ts

                    session.query(model_class).filter(
                        getattr(model_class, pk_field) == getattr(existing, pk_field)
                    ).update(update_payload)
                    # 记录变更日志（record_id 统一用表主键 id）
                    self.record_change_log(
                        session, model_class.__tablename__, getattr(existing, "id", None), changed
                    )
                    logger.info("update %s %s=%s changed=%s", model_class.__name__, pk_field, pk_value, list(changed))
                    return True
                return False

            # 新增
            obj = model_class()
            for k, v in incoming.items():
                if isinstance(v, Enum):
                    v = v.value
                if hasattr(obj, k):
                    setattr(obj, k, v)

            if before_insert:
                before_insert(obj, incoming)

            if hasattr(obj, "create_time") and not getattr(obj, "create_time", None):
                setattr(obj, "create_time", now_ts)
            if hasattr(obj, "update_time"):
                setattr(obj, "update_time", now_ts)

            session.add(obj)
            logger.info("insert %s %s=%s", model_class.__name__, pk_field, incoming.get(pk_field, pk_value))
            return True

        except Exception as e:
            logger.error("smart_update 失败 model=%s: %s", model_class.__name__, e)
            raise

    # ---- 批量 upsert ----
    def smart_update_batch(
        self,
        session,
        model_class,
        data_list: list[dict],
        pk_field: str = "id",
        ignore_fields: set | None = None,
        before_insert: callable | None = None,
    ) -> int:
        """批量智能更新/插入。

        :return: 成功处理的记录数（插入 + 更新）
        """
        if not data_list:
            return 0

        now_ts = int(time.time())
        default_ignore = {pk_field, "create_time", "update_time", "time_created"}
        if ignore_fields:
            default_ignore.update(ignore_fields)

        # 按主键去重，保留最新数据
        unique_data_map = {}
        pk_values = []
        for data in data_list:
            pk_val = data.get(pk_field)
            if pk_val:
                pk_values.append(pk_val)
                unique_data_map[pk_val] = data
            else:
                logger.warning("[smart_update_batch] 缺少主键 %s，跳过该条数据", pk_field)

        if not pk_values:
            return 0

        try:
            existing_records = (
                session.query(model_class)
                .filter(getattr(model_class, pk_field).in_(pk_values))
                .all()
            )
            existing_map = {getattr(r, pk_field): r for r in existing_records}

            new_objects = []
            updated_count = 0

            for pk_val, data in unique_data_map.items():
                existing = existing_map.get(pk_val)
                incoming = {k: v for k, v in data.items() if hasattr(model_class, k)}
                incoming = {k: (v.value if isinstance(v, Enum) else v) for k, v in incoming.items()}

                if existing:
                    changed = self.compare_changes(existing, incoming, ignore_fields=default_ignore)
                    if changed:
                        update_payload = incoming.copy()
                        if hasattr(model_class, "update_time"):
                            update_payload["update_time"] = now_ts
                        session.query(model_class).filter(
                            getattr(model_class, pk_field) == getattr(existing, pk_field)
                        ).update(update_payload)
                        # 记录变更日志（record_id 统一用表主键 id）
                        self.record_change_log(
                            session, model_class.__tablename__, getattr(existing, "id", None), changed
                        )
                        updated_count += 1
                else:
                    obj = model_class()
                    for k, v in incoming.items():
                        if isinstance(v, Enum):
                            v = v.value
                        if hasattr(obj, k):
                            setattr(obj, k, v)
                    if before_insert:
                        before_insert(obj, incoming)
                    if hasattr(obj, "create_time") and not getattr(obj, "create_time", None):
                        setattr(obj, "create_time", now_ts)
                    if hasattr(obj, "update_time"):
                        setattr(obj, "update_time", now_ts)
                    new_objects.append(obj)

            if new_objects:
                session.add_all(new_objects)
                updated_count += len(new_objects)

            return updated_count

        except Exception as e:
            logger.error("smart_update_batch 失败 model=%s: %s", model_class.__name__, e)
            raise

    # ---- ORM -> dict ----
    def orm_to_dict(self, obj, *, include: set | None = None, exclude: set | None = None) -> dict:
        """ORM 对象转 dict。

        优先级：include > 模型 __public_fields__ > 全部字段。
        """
        mapper = inspect(obj).mapper

        if include is not None:
            final_keys = set(include)
        elif hasattr(obj, "__public_fields__"):
            final_keys = set(obj.__public_fields__)
        else:
            final_keys = {c.key for c in mapper.column_attrs}

        if exclude:
            final_keys -= set(exclude)

        return {key: getattr(obj, key) for key in final_keys}


# 全局单例实例，业务代码可直接 import 使用
db = BaseDb()
