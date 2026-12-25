from __future__ import annotations

from src.db.models.movies import Movie
from src.db.session import BaseDb


class MovieRepository:
    """豆瓣电影表的数据访问封装。

    session 在内部通过 session_scope 管理，业务层无需获取/传入 session。
    """

    def __init__(self, db: BaseDb | None = None):
        self._db = db or BaseDb()

    def upsert(self, data: dict, ignore_fields: set | None = None) -> bool:
        """按 douban_id 去重 upsert（douban_id 是业务唯一键）。"""
        with self._db.session_scope() as session:
            return self._db.smart_update(
                session, Movie, data, pk_field="douban_id", ignore_fields=ignore_fields
            )

    def upsert_batch(self, data: list, ignore_fields: set | None = None) -> int:
        """按 douban_id 去重 upsert（douban_id 是业务唯一键）。"""
        with self._db.session_scope() as session:
            return self._db.smart_update_batch(
                session, Movie, data, pk_field="douban_id", ignore_fields=ignore_fields
            )

    def find_by_douban_id(self, douban_id: int) -> dict | None:
        """按 douban_id 查询，返回 dict（session 关闭后 ORM 对象会 detached，故转 dict）。"""
        with self._db.session_scope() as session:
            movie = session.query(Movie).filter(Movie.douban_id == douban_id).first()
            return self._db.orm_to_dict(movie) if movie else None

    def find_not_fetched(self, movie_type: int = 1) -> list[dict]:
        """查询所有未抓取详情的记录（is_get_detail=0），返回 dict 列表。"""
        with self._db.session_scope() as session:
            movies = (
                session.query(Movie)
                .filter(Movie.type == movie_type)
                .filter(Movie.is_get_detail == 0)
                .all()
            )
            return [self._db.orm_to_dict(m) for m in movies]

    def mark_detail_fetched_batch(self, douban_ids: list[int]) -> int:
        """批量标记已抓取详情，返回更新的记录数。"""
        if not douban_ids:
            return 0
        with self._db.session_scope() as session:
            return session.query(Movie).filter(
                Movie.douban_id.in_(douban_ids)
            ).update({"is_get_detail": 1}, synchronize_session=False)
