import json

from src.core.constants import MovieType
from src.db import MovieRepository, log_task
from src.sdk.crawlers.client import DoubanClient


class RecentHotMoviesService:
    def __init__(self):
        self.client = DoubanClient()
        self.movie_repository = MovieRepository()

    @log_task("recent_hot_movie")
    def run(self):
        movies = self.client.recent_hot_movies.fetch_recent_hot_movies()
        data = self.parse_items(movies)
        if data:
            self.movie_repository.upsert_batch(data)
            print(f"批量保存最近热门电影列表成功：{len(data)}场")
        total = len(data) if data else 0
        return total, total, 0

    def parse_items(self, items):
        if not isinstance(items, list):
            raise (TypeError("items must be a list"))

        movies = []
        for item in items:
            movie_data = {
                "douban_id": int(item.get("id")),
                "type": MovieType.from_string(item.get("type")),
                "title": item.get("title"),
                "subtitle": item.get("card_subtitle"),
                "pictures": json.dumps(item.get("pic"), ensure_ascii=False) if item.get("pic") else None,
                "rating": json.dumps(item.get("rating"), ensure_ascii=False) if item.get("rating") else None,
            }
            movies.append(movie_data)

        return movies