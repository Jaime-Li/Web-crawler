import json
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.core.constants import MovieType
from src.db import MovieRepository, log_task
from src.sdk.crawlers.client import DoubanClient


class MovieDetailService:
    """抓取电影详情：一次查出所有 is_get_detail=0，每批 5 条并发抓取，抓完一次性写库。"""

    BATCH_SIZE = 1
    MIN_SLEEP = 10.0
    MAX_SLEEP = 12.0
    MOVIE_TYPE = MovieType.MOVIE

    def __init__(self):
        self.client = DoubanClient()
        self.movie_repository = MovieRepository()
        self._detail_sdk = self.client.movie_detail

    @log_task("movie_detail")
    def run(self):
        movies = self.movie_repository.find_not_fetched(self.MOVIE_TYPE)
        if not movies:
            print("无待抓取详情的电影")
            return 0, 0, 0

        total = len(movies)
        print(f"待抓取详情电影：{total} 部")

        all_details = []  # 收集所有成功抓取的详情数据
        for i in range(0, total, self.BATCH_SIZE):
            batch = movies[i:i + self.BATCH_SIZE]
            all_details.extend(self._fetch_batch(batch))

            if i + self.BATCH_SIZE < total:
                sleep_time = random.uniform(self.MIN_SLEEP, self.MAX_SLEEP)
                print(f"电影本批完成，sleep {sleep_time:.1f}s 后继续下一批")
                time.sleep(sleep_time)

        # 所有抓取完成后，一次性写库
        self._save_all(all_details)
        success = len(all_details)
        return total, success, total - success

    def _fetch_batch(self, batch: list[dict]) -> list[dict]:
        """并发抓取一批，返回成功抓取的详情数据；单条失败跳过，不影响其它。"""
        results = []
        with ThreadPoolExecutor(max_workers=self.BATCH_SIZE) as pool:
            futures = {pool.submit(self._fetch_one, movie): movie for movie in batch}
            for future in as_completed(futures):
                movie = futures[future]
                try:
                    data = future.result()
                    if data:
                        results.append(data)
                except Exception as exc:
                    print(f"电影抓取详情失败 douban_id={movie['douban_id']}: {exc}")
        return results

    def _fetch_one(self, movie: dict) -> dict:
        """抓取单条详情并清洗，只返回数据，不写库。"""
        douban_id = movie["douban_id"]
        detail = self._detail_sdk.fetch_detail(douban_id)
        return self._parse_detail(detail, douban_id)

    def _save_all(self, details: list[dict]):
        """一次性批量写库：upsert 详情 + 标记 is_get_detail=1。"""
        if not details:
            print("电影本次无成功抓取的详情，跳过写库")
            return

        douban_ids = [d["douban_id"] for d in details]
        updated = self.movie_repository.upsert_batch(details)
        marked = self.movie_repository.mark_detail_fetched_batch(douban_ids)
        print(f"电影详情写入完成：upsert {updated} 条，标记已抓取 {marked} 条")

    @staticmethod
    def _parse_detail(detail: dict, douban_id: int) -> dict:
        """清洗详情数据：list/dict 字段序列化为 JSON 字符串。"""

        def to_json(value):
            return json.dumps(value, ensure_ascii=False) if value else None

        pubdate = detail.get("pubdate")
        return {
            "douban_id": douban_id,
            "title": detail.get("title"),
            "type": MovieType.from_string(detail.get("type")),
            "rating": to_json(detail.get("rating")),
            "pictures": to_json(detail.get("pic")),
            "directors": to_json(detail.get("directors")),
            "actors": to_json(detail.get("actors")),
            "genres": to_json(detail.get("genres")),
            "languages": to_json(detail.get("languages")),
            "countries": to_json(detail.get("countries")),
            "pubdate": pubdate if isinstance(pubdate, str) else to_json(pubdate),
            "durations": to_json(detail.get("durations")),
            "intro": detail.get("intro"),
            "url_link": detail.get("url"),
        }
