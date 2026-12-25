from __future__ import annotations

import logging
from typing import Optional

from src.sdk.common.exceptions import HTTPStatusError, ParseError, RateLimitError
from src.sdk.common.http import HttpClient
from src.sdk.crawlers.config import DoubanConfig
from src.utils.logger import get_logger


class RecentHotTvs:
    """豆瓣最近热门电视剧 SDK。"""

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

    def fetch_recent_hot_tv(self) -> list:
        """抓取最近热门电视剧。"""
        url = f"{self._config.base_url}{self._config.recent_hot_tv_path}"
        try:
            resp = self._primary.get(url, params={"limit": self.limit})
            data = resp.json()
            items = data.get("items")
            if not isinstance(items, list):
                raise ParseError("豆瓣最近热门电视剧接口响应结构不符合预期", url=url)
            return items
        except (HTTPStatusError, RateLimitError) as exc:
            if self._fallback is None:
                raise
            self._logger.warning("requests 被拦截，改用 curl_cffi 兜底: %s", exc)
            resp = self._fallback.get(url, params={"limit": self.limit})
            return resp.json().get("items")
