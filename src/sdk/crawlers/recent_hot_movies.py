from __future__ import annotations

import logging
from typing import Any, Optional

from src.sdk.common.exceptions import HTTPStatusError, ParseError, RateLimitError
from src.sdk.common.http import HttpClient
from src.sdk.crawlers.config import DoubanConfig
from src.utils.logger import get_logger


class RecentHotMovies:
    """豆瓣最近热门电影 SDK。"""

    def __init__(
        self,
        config: DoubanConfig,
        primary: HttpClient,
        fallback: Optional[HttpClient] = None,
        logger: Optional[logging.Logger] = None,
    ):
        self._config = config
        self._primary = primary
        self._fallback = fallback
        self._logger = logger or get_logger("douban.app")
        self.limit = 50

    def _fetch_one(self, http, url: str) -> list:
        resp = http.get(url, params={"limit": self.limit})
        data = resp.json()
        items = data.get("items")
        if not isinstance(items, list):
            raise ParseError("豆瓣最近热门电影接口响应结构不符合预期", url=url)
        return items

    def fetch_recent_hot_movies(self) -> list:
        """抓取最近热门电影。requests 被拦截（403/429）时自动切 curl_cffi 兜底。"""
        url = f"{self._config.base_url}{self._config.recent_hot_movie_path}"
        try:
            return self._fetch_one(self._primary, url)
        except (HTTPStatusError, RateLimitError) as exc:
            if self._fallback is None:
                raise
            self._logger.warning("requests 被拦截，改用 curl_cffi 兜底: %s", exc)
            return self._fetch_one(self._fallback, url)

    def fetch_many(self, urls: list[str]) -> list[Any]:
        """线程并发抓取演示：同一个 client 实例跨线程共享是线程安全的。"""
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=8) as pool:
            return list(pool.map(self._primary.get, urls))
