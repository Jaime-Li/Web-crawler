"""ORM 模型：所有表模型统一放这里（alembic 的 target_metadata 从这里收集）。"""

from src.db.models.crawl_task_log import CrawlTaskLog
from src.db.models.data_change_log import DataChangeLog
from src.db.models.movies import Movie

__all__ = ["CrawlTaskLog", "DataChangeLog", "Movie"]
