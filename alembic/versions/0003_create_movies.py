"""create movies table

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "movies",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("douban_id", sa.BigInteger(), nullable=False, comment="豆瓣id"),
        sa.Column("type", sa.SmallInteger(), nullable=False, server_default="1", comment="类型:1=movie;2=tv"),
        sa.Column("title", sa.String(length=500), nullable=False, comment="电影名"),
        sa.Column("subtitle", sa.String(length=1000), nullable=True, comment="摘要"),
        sa.Column("pictures", sa.Text(), nullable=True, comment="图片集合"),
        sa.Column("rating", sa.String(length=1000), nullable=True, comment="评分集合"),
        sa.Column("directors", sa.String(length=1000), nullable=True, comment="导演"),
        sa.Column("actors", sa.Text(), nullable=True, comment="演员"),
        sa.Column("countries", sa.String(length=1000), nullable=True, comment="国家"),
        sa.Column("genres", sa.String(length=1000), nullable=True, comment="电影类型"),
        sa.Column("languages", sa.String(length=1000), nullable=True, comment="语言"),
        sa.Column("pubdate", sa.String(length=1000), nullable=True, comment="上映日期"),
        sa.Column("durations", sa.String(length=1000), nullable=True, comment="片长"),
        sa.Column("intro", sa.Text(), nullable=True, comment="简介"),
        sa.Column("url_link", sa.String(length=500), nullable=True, comment="豆瓣链接"),
        sa.Column("views", sa.Integer(), nullable=False, server_default="0", comment="浏览次数"),
        sa.Column("is_get_detail", sa.SmallInteger(), nullable=False, server_default="0", comment="是否已抓取详情"),
        sa.Column("create_time", sa.BigInteger(), nullable=False, server_default="0", comment="创建时间"),
        sa.Column("update_time", sa.BigInteger(), nullable=False, server_default="0", comment="更新时间"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("douban_id", name="douban_id_index"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        comment="电影表",
    )
    op.create_index("type_index", "movies", ["type"])
    op.create_index("title_index", "movies", ["title"], mysql_length=191)
    op.create_index("detail_index", "movies", ["is_get_detail"])


def downgrade() -> None:
    op.drop_index("detail_index", table_name="movies")
    op.drop_index("title_index", table_name="movies")
    op.drop_index("type_index", table_name="movies")
    op.drop_table("movies")
