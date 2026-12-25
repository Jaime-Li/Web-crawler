from __future__ import annotations

import functools
import time

from src.core.constants import CrawlTaskStatus
from src.db.models.crawl_task_log import CrawlTaskLog
from src.db.session import BaseDb


class CrawlTaskLogRepository:
    """爬虫任务执行日志的数据访问。"""

    def __init__(self, db: BaseDb | None = None):
        self._db = db or BaseDb()

    def record(
        self,
        task_name: str,
        start_time: float,
        end_time: float,
        status: int,
        total_count: int = 0,
        success_count: int = 0,
        fail_count: int = 0,
        error_msg: str | None = None,
    ) -> None:
        with self._db.session_scope() as session:
            session.add(CrawlTaskLog(
                task_name=task_name,
                start_time=int(start_time),
                end_time=int(end_time),
                duration=round(end_time - start_time, 2),
                status=status,
                total_count=total_count,
                success_count=success_count,
                fail_count=fail_count,
                error_msg=error_msg,
                create_time=int(time.time()),
            ))


def log_task(task_name: str):
    """装饰器：自动记录任务执行日志。

    被装饰方法应返回 ``(total_count, success_count, fail_count)`` 三元组；
    抛异常时记录为失败状态并重新抛出。
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            repo = CrawlTaskLogRepository()
            start = time.time()
            total = success = fail = 0
            error_msg = None
            status = CrawlTaskStatus.SUCCESS
            try:
                result = func(self, *args, **kwargs)
                if isinstance(result, tuple) and len(result) == 3:
                    total, success, fail = result
            except Exception as exc:
                status = CrawlTaskStatus.FAILED
                error_msg = str(exc)
                raise
            else:
                if fail > 0:
                    status = (
                        CrawlTaskStatus.PARTIAL if success > 0
                        else CrawlTaskStatus.FAILED
                    )
            finally:
                repo.record(
                    task_name=task_name,
                    start_time=start,
                    end_time=time.time(),
                    status=status,
                    total_count=total,
                    success_count=success,
                    fail_count=fail,
                    error_msg=error_msg,
                )

        return wrapper

    return decorator
