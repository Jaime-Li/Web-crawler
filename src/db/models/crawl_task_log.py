from sqlalchemy import BigInteger, Float, Index, Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class CrawlTaskLog(Base):
    """爬虫任务执行日志表：记录每个任务一次运行的起止时间、耗时、状态和条数。"""

    __tablename__ = "crawl_task_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="任务名")
    start_time: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, comment="开始时间(unix时间戳)")
    end_time: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, comment="结束时间(unix时间戳)")
    duration: Mapped[float] = mapped_column(Float, nullable=False, default=0, comment="耗时(秒)")
    status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, comment="状态:0=成功 1=失败 2=部分成功")
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="总条数")
    success_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="成功条数")
    fail_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="失败条数")
    error_msg: Mapped[str | None] = mapped_column(Text, comment="错误信息")
    create_time: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, comment="记录创建时间(unix时间戳)")

    __table_args__ = (
        Index("idx_task_name", "task_name"),
        Index("idx_start_time", "start_time"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "comment": "任务执行日志"},
    )
