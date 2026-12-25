"""create crawl_task_log table

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-18

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "crawl_task_log",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("task_name", sa.String(length=64), nullable=False, comment="任务名"),
        sa.Column("start_time", sa.BigInteger(), nullable=False, server_default="0", comment="开始时间(unix时间戳)"),
        sa.Column("end_time", sa.BigInteger(), nullable=False, server_default="0", comment="结束时间(unix时间戳)"),
        sa.Column("duration", sa.Float(), nullable=False, server_default="0", comment="耗时(秒)"),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="0", comment="状态:0=成功 1=失败 2=部分成功"),
        sa.Column("total_count", sa.Integer(), nullable=False, server_default="0", comment="总条数"),
        sa.Column("success_count", sa.Integer(), nullable=False, server_default="0", comment="成功条数"),
        sa.Column("fail_count", sa.Integer(), nullable=False, server_default="0", comment="失败条数"),
        sa.Column("error_msg", sa.Text(), nullable=True, comment="错误信息"),
        sa.Column("create_time", sa.BigInteger(), nullable=False, server_default="0", comment="记录创建时间(unix时间戳)"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        comment="任务执行日志",
    )
    op.create_index("idx_task_name", "crawl_task_log", ["task_name"])
    op.create_index("idx_start_time", "crawl_task_log", ["start_time"])


def downgrade() -> None:
    op.drop_index("idx_start_time", table_name="crawl_task_log")
    op.drop_index("idx_task_name", table_name="crawl_task_log")
    op.drop_table("crawl_task_log")
