from __future__ import annotations

from typing import Optional


class ApiError(Exception):
    """SDK 所有异常的基类。

    Attributes:
        url: 请求地址。
        status_code: HTTP 状态码，网络层错误时可能为 None。
        body: 响应体（已截断），便于排查。
        retryable: 是否值得自动重试。
    """

    retryable: bool = False

    def __init__(
        self,
        message: str,
        *,
        url: str = "",
        status_code: Optional[int] = None,
        body: Optional[str] = None,
    ):
        super().__init__(message)
        self.url = url
        self.status_code = status_code
        self.body = body


class NetworkError(ApiError):
    """连接失败、DNS 解析失败等网络层错误。"""
    retryable = True


class RequestTimeoutError(ApiError):
    """请求超时。"""
    retryable = True


class RateLimitError(ApiError):
    """HTTP 429 被限流。"""
    retryable = True


class HTTPStatusError(ApiError):
    """其它 4xx/5xx 状态码错误（重试与否由状态码决定）。"""


class ParseError(ApiError):
    """响应体解析失败或结构不符合预期。"""
