from __future__ import annotations

import logging
import threading
from typing import Any, Mapping, Optional

from curl_cffi import requests as curl_requests

from src.sdk.common.circuit_breaker import CircuitBreaker
from src.sdk.common.config import HttpClientConfig, build_proxies
from src.sdk.common.exceptions import NetworkError, RequestTimeoutError
from src.sdk.common.http import HttpClient
from src.sdk.common.user_agents import random_user_agent


class CurlCffiHttpClient(HttpClient):
    """基于 curl_cffi 的线程安全客户端。

    通过 ``impersonate`` 伪装浏览器 TLS/HTTP2 指纹，用于绕过仅凭 requests
    无法请求的接口（如豆瓣等站点的 TLS 指纹校验）。同样每个线程一个 Session。
    """

    def __init__(
        self,
        config: HttpClientConfig,
        impersonate: str = "chrome",
        logger: Optional[logging.Logger] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        no_keep_alive: bool = False,
        circuit_breaker: Optional[CircuitBreaker] = None,
    ):
        super().__init__(config, logger, extra_headers, no_keep_alive, circuit_breaker)
        self._impersonate = impersonate
        self._local = threading.local()

    def _create_session(self):
        session = curl_requests.Session(impersonate=self._impersonate)
        session.headers.update(dict(self._config.default_headers))
        session.headers.update(self._extra_headers)
        # 随机轮换 User-Agent
        session.headers["User-Agent"] = random_user_agent()
        proxies = build_proxies()
        if proxies:
            session.proxies = proxies
        return session

    def _get_session(self):
        if self._no_keep_alive:
            # 每次新建 session（新连接 → 配合代理隧道切换 IP）
            return self._create_session()
        session = getattr(self._local, "session", None)
        if session is None:
            session = self._create_session()
            self._local.session = session
        return session

    def _send(self, method: str, url: str, params: Optional[dict[str, Any]] = None, **kwargs):
        session = self._get_session()
        try:
            return session.request(method, url, params=params, timeout=self._config.timeout, **kwargs)
        except curl_requests.exceptions.Timeout as exc:
            raise RequestTimeoutError(f"请求超时: {exc}", url=url) from exc
        except curl_requests.exceptions.RequestException as exc:
            raise NetworkError(f"请求异常: {exc}", url=url) from exc
