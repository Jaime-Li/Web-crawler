from __future__ import annotations

from typing import Optional

from src.sdk.common.config import HttpClientConfig
from src.sdk.common.http import HttpClient, RequestsHttpClient
from src.sdk.common.http_curl import CurlCffiHttpClient
from src.sdk.crawlers.config import DoubanConfig
from src.sdk.crawlers.movie_detail import MovieDetail
from src.sdk.crawlers.recent_hot_movies import RecentHotMovies
from src.sdk.crawlers.recent_hot_tvs import RecentHotTvs
from src.sdk.crawlers.tv_detail import TvDetail
from src.utils.logger import get_logger


class DoubanClient:
    """豆瓣业务统一入口。

    集中初始化豆瓣配置、HTTP 客户端（主 + 兜底），再把依赖注入到各业务 SDK，
    避免每个 SDK 重复初始化，也避免 SDK 反向依赖 client 造成循环导入。
    """

    def __init__(
        self,
        config: Optional[DoubanConfig] = None,
        impersonate: str = "chrome",
    ):
        self.config = config or DoubanConfig()
        http_config = HttpClientConfig()
        # 常规客户端：复用连接（列表接口抓取用，性能好）
        self.primary: HttpClient = RequestsHttpClient(
            http_config, extra_headers=self.config.headers
        )
        self.fallback: HttpClient = CurlCffiHttpClient(
            http_config, impersonate=impersonate, extra_headers=self.config.headers
        )
        # 换 IP 客户端：每次请求新建连接（详情抓取用，配合代理隧道切换 IP）
        self.primary_fresh: HttpClient = RequestsHttpClient(
            http_config, extra_headers=self.config.headers, no_keep_alive=True
        )
        self.fallback_fresh: HttpClient = CurlCffiHttpClient(
            http_config, impersonate=impersonate,
            extra_headers=self.config.headers, no_keep_alive=True,
        )
        self.logger = get_logger("douban.app")
        # 依赖注入：把各 SDK 需要的配置/客户端/日志传进去
        self.recent_hot_movies = RecentHotMovies(
            self.config, self.primary, self.fallback, self.logger
        )
        self.recent_hot_tvs = RecentHotTvs(
            self.config, self.primary, self.fallback, self.logger
        )
        self.movie_detail = MovieDetail(
            self.config, self.primary_fresh, self.fallback_fresh, self.logger
        )
        self.tv_detail = TvDetail(
            self.config, self.primary_fresh, self.fallback_fresh, self.logger
        )
