from sqlalchemy import BigInteger, Index, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class DataChangeLog(Base):
    """数据变更日志表：一次 update 记录一条，变更前/后字段值用 JSON 保存。"""

    __tablename__ = "data_change_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    table_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="表名")
    record_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="记录主键id")
    old_data: Mapped[dict | None] = mapped_column(JSON, comment="变更前字段值(JSON)")
    new_data: Mapped[dict | None] = mapped_column(JSON, comment="变更后字段值(JSON)")
    changed_at: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="变更时间(unix时间戳)")

    __table_args__ = (
        Index("idx_changed_at", "changed_at"),
        Index("idx_table_record", "table_name", "record_id"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "comment": "数据变更日志"},
    )
