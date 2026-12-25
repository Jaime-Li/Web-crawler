"""数据访问封装：每表一个文件，放该表除 BaseDb 通用能力外的单独方法。"""

from src.db.repositories.crawl_task_log import CrawlTaskLogRepository, log_task
from src.db.repositories.movies import MovieRepository

__all__ = ["CrawlTaskLogRepository", "MovieRepository", "log_task"]
