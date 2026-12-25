"""create data_change_log table and cleanup event

Revision ID: 0001
Revises:
Create Date: 2026-12-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "data_change_log",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("table_name", sa.String(length=64), nullable=False, comment="表名"),
        sa.Column("record_id", sa.BigInteger(), nullable=False, comment="记录主键id"),
        sa.Column("old_data", sa.JSON(), nullable=True, comment="变更前字段值(JSON)"),
        sa.Column("new_data", sa.JSON(), nullable=True, comment="变更后字段值(JSON)"),
        sa.Column("changed_at", sa.BigInteger(), nullable=False, comment="变更时间(unix时间戳)"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        comment="数据变更日志",
    )
    op.create_index("idx_changed_at", "data_change_log", ["changed_at"])
    op.create_index("idx_table_record", "data_change_log", ["table_name", "record_id"])

    # 创建定时清理事件：每天删除 15 天前（1296000 秒）的变更日志
    op.execute(
        """
        CREATE EVENT IF NOT EXISTS cleanup_data_change_log
        ON SCHEDULE EVERY 1 DAY
        DO DELETE FROM data_change_log WHERE changed_at < UNIX_TIMESTAMP() - 1296000
        """
    )
    # 尝试开启 event_scheduler（需要 SUPER 权限，失败不影响建表）
    try:
        op.execute("SET GLOBAL event_scheduler = ON")
    except Exception:
        pass


def downgrade() -> None:
    op.execute("DROP EVENT IF EXISTS cleanup_data_change_log")
    op.drop_index("idx_table_record", table_name="data_change_log")
    op.drop_index("idx_changed_at", table_name="data_change_log")
    op.drop_table("data_change_log")
