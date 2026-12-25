from __future__ import annotations

import logging
from typing import Optional

from src.sdk.common.exceptions import HTTPStatusError, ParseError, RateLimitError
from src.sdk.common.http import HttpClient
from src.sdk.crawlers.config import DoubanConfig
from src.utils.logger import get_logger


class MovieDetail:
    """豆瓣电影详情 SDK。"""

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

    def fetch_detail(self, movie_id: int):
        url = self._config.base_url + (self._config.movie_info_path % movie_id)
        try:
            resp = self._primary.get(url)
            data = resp.json()
            if not isinstance(data, dict):
                raise ParseError("豆瓣电影详情接口响应结构不符合预期", url=url)
            return data
        except (HTTPStatusError, RateLimitError) as exc:
            if self._fallback is None:
                raise
            self._logger.warning("requests 被拦截，改用 curl_cffi 兜底: %s", exc)
            return self._fallback.get(url).json()
