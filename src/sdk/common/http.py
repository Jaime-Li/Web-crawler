from __future__ import annotations

import logging
import threading
import time
from abc import ABC, abstractmethod
from typing import Any, Mapping, Optional

import requests

from src.sdk.common.circuit_breaker import CircuitBreaker, CircuitBreakerError
from src.sdk.common.config import HttpClientConfig, build_proxies
from src.sdk.common.exceptions import (
    ApiError,
    HTTPStatusError,
    NetworkError,
    RateLimitError,
    RequestTimeoutError,
)
from src.sdk.common.user_agents import random_user_agent
from src.utils.logger import get_logger


def _truncate(text: Optional[str], limit: int = 500) -> str:
    if text is None:
        return ""
    return text if len(text) <= limit else text[:limit] + "..."


class HttpClient(ABC):
    """线程安全的 HTTP 客户端基类。

    重试、指数退避、日志、状态码处理都在这里统一完成。子类只需实现
    ``_send``（真正发一次请求，并把底层异常转成 ``NetworkError`` /
    ``RequestTimeoutError``）。因此多个线程并发共享同一个客户端实例是安全的。
    """

    def __init__(
        self,
        config: HttpClientConfig,
        logger: Optional[logging.Logger] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        no_keep_alive: bool = False,
        circuit_breaker: Optional[CircuitBreaker] = None,
    ):
        self._config = config
        self.logger = logger or get_logger("douban.http")
        # 业务层额外请求头，会在 session 建立时合并到通用默认头之上（覆盖同名键）
        self._extra_headers = dict(extra_headers or {})
        # 每次请求新建连接（配合代理隧道切换 IP，不复用 keep-alive 连接）
        self._no_keep_alive = no_keep_alive
        # 熔断器（连续失败达到阈值后暂停请求）
        self._circuit_breaker = circuit_breaker

    # ---- 对外接口 ----
    def get(self, url: str, params: Optional[dict[str, Any]] = None, **kwargs):
        return self.request("GET", url, params=params, **kwargs)

    def request(self, method: str, url: str, params: Optional[dict[str, Any]] = None, **kwargs):
        if self._circuit_breaker and not self._circuit_breaker.allow_request():
            raise CircuitBreakerError(f"熔断器已打开，暂停请求: {url}")

        last_exc: Optional[ApiError] = None
        for attempt in range(1, self._config.retries + 1):
            try:
                resp = self._send(method, url, params=params, **kwargs)
            except ApiError as exc:
                last_exc = exc
                if not exc.retryable or attempt >= self._config.retries:
                    if self._circuit_breaker:
                        self._circuit_breaker.record_failure()
                    print(f"%s %s 失败: %s", method, url, exc)
                    raise
                self._sleep(attempt, exc)
                continue

            # 拿到响应，处理状态码
            if resp.status_code in self._config.retry_status:
                exc = self._status_exception(resp, url)
                last_exc = exc
                if attempt >= self._config.retries:
                    if self._circuit_breaker:
                        self._circuit_breaker.record_failure()
                    print(f"%s %s 失败: %s", method, url, exc)
                    raise exc
                retry_after = self._parse_retry_after(resp)
                self._sleep(attempt, exc, retry_after)
                continue

            if resp.status_code >= 400:
                exc = HTTPStatusError(
                    f"HTTP {resp.status_code}",
                    url=url,
                    status_code=resp.status_code,
                    body=_truncate(resp.text),
                )
                if self._circuit_breaker:
                    self._circuit_breaker.record_failure()
                self.logger.warning("%s %s 失败: %s", method, url, exc)
                raise exc

            if self._circuit_breaker:
                self._circuit_breaker.record_success()
            return resp

        # 正常逻辑下不会走到这里（循环内已完成重试并 raise）
        raise last_exc  # type: ignore[misc]

    # ---- 子类实现 ----
    @abstractmethod
    def _send(self, method: str, url: str, params: Optional[dict[str, Any]] = None, **kwargs):
        """发起一次请求并返回响应对象；网络/超时错误抛 NetworkError/RequestTimeoutError。"""

    # ---- 内部 ----
    def _status_exception(self, resp, url: str) -> ApiError:
        if resp.status_code == 429:
            return RateLimitError(
                "HTTP 429 Too Many Requests",
                url=url,
                status_code=429,
                body=_truncate(resp.text),
            )
        return HTTPStatusError(
            f"HTTP {resp.status_code}",
            url=url,
            status_code=resp.status_code,
            body=_truncate(resp.text),
        )

    def _sleep(self, attempt: int, exc: ApiError, retry_after: Optional[float] = None) -> None:
        if retry_after is not None:
            delay = retry_after
        else:
            delay = min(self._config.backoff * (2 ** (attempt - 1)), self._config.max_backoff)
        print(f"重试 %d/%d，%.1fs 后重试（%s）", attempt, self._config.retries, delay, exc)
        time.sleep(delay)

    @staticmethod
    def _parse_retry_after(resp) -> Optional[float]:
        """解析 Retry-After 响应头，返回等待秒数；无则返回 None。

        支持两种格式：秒数（如 "120"）和 HTTP 日期（如 "Wed, 21 Oct 2026 07:28:00 GMT"）。
        """
        retry_after = resp.headers.get("Retry-After")
        if not retry_after:
            return None
        try:
            return float(retry_after)
        except ValueError:
            pass
        # HTTP 日期格式
        from email.utils import parsedate_to_datetime
        from datetime import datetime, timezone

        try:
            retry_time = parsedate_to_datetime(retry_after)
            if retry_time.tzinfo is None:
                retry_time = retry_time.replace(tzinfo=timezone.utc)
            return max(0.0, (retry_time - datetime.now(timezone.utc)).total_seconds())
        except Exception:
            return None


class RequestsHttpClient(HttpClient):
    """基于 requests 的线程安全客户端。

    通过 ``threading.local`` 为每个线程维护独立的 ``requests.Session``，
    避免多线程共享 Session 时 cookies/headers 的并发竞争。
    """

    def __init__(
        self,
        config: HttpClientConfig,
        logger: Optional[logging.Logger] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        no_keep_alive: bool = False,
        circuit_breaker: Optional[CircuitBreaker] = None,
    ):
        super().__init__(config, logger, extra_headers, no_keep_alive, circuit_breaker)
        self._local = threading.local()

    def _get_session(self) -> requests.Session:
        session = getattr(self._local, "session", None)
        if session is None:
            session = requests.Session()
            session.headers.update(dict(self._config.default_headers))
            session.headers.update(self._extra_headers)
            # 随机轮换 User-Agent
            session.headers["User-Agent"] = random_user_agent()
            if self._no_keep_alive:
                # 关闭 keep-alive，每次请求新建连接（配合代理隧道切换 IP）
                session.headers["Connection"] = "close"
            proxies = build_proxies()
            if proxies:
                session.proxies.update(proxies)
            self._local.session = session
        return session

    def _send(self, method: str, url: str, params: Optional[dict[str, Any]] = None, **kwargs):
        session = self._get_session()
        try:
            return session.request(method, url, params=params, timeout=self._config.timeout, **kwargs)
        except requests.exceptions.Timeout as exc:
            raise RequestTimeoutError(f"请求超时: {exc}", url=url) from exc
        except requests.exceptions.ConnectionError as exc:
            raise NetworkError(f"连接失败: {exc}", url=url) from exc
        except requests.exceptions.RequestException as exc:
            raise NetworkError(f"请求异常: {exc}", url=url) from exc
