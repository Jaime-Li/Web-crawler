from sqlalchemy import BigInteger, Index, Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db.base import Base


class Movie(Base):
    """豆瓣电影表。"""

    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    douban_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="豆瓣id")
    type: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1, comment="类型:1=movie;2=tv")
    title: Mapped[str] = mapped_column(String(500), nullable=False, comment="电影名")
    subtitle: Mapped[str | None] = mapped_column(String(1000), comment="摘要")
    pictures: Mapped[str | None] = mapped_column(Text, comment="图片集合")
    rating: Mapped[str | None] = mapped_column(String(1000), comment="评分集合")
    directors: Mapped[str | None] = mapped_column(String(1000), comment="导演")
    actors: Mapped[str | None] = mapped_column(Text, comment="演员")
    countries: Mapped[str | None] = mapped_column(String(1000), comment="国家")
    genres: Mapped[str | None] = mapped_column(String(1000), comment="电影类型")
    languages: Mapped[str | None] = mapped_column(String(1000), comment="语言")
    pubdate: Mapped[str | None] = mapped_column(String(1000), comment="上映日期")
    durations: Mapped[str | None] = mapped_column(String(1000), comment="片长")
    intro: Mapped[str | None] = mapped_column(Text, comment="简介")
    url_link: Mapped[str | None] = mapped_column(String(500), comment="豆瓣链接")
    views: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="浏览次数")
    is_get_detail: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, comment="是否已抓取详情")
    create_time: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, comment="创建时间")
    update_time: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0, comment="更新时间")

    __table_args__ = (
        Index("douban_id_index", "douban_id", unique=True),
        Index("type_index", "type"),
        # title 太长（500 字符），utf8mb4 下索引超限，用前缀索引
        Index("title_index", "title", mysql_length=191),
        Index("detail_index", "is_get_detail"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "comment": "电影表"},
    )
