"""通用基础设施（common）：线程安全的 HTTP 客户端、配置与异常体系。"""

from src.sdk.common.config import HttpClientConfig
from src.sdk.common.exceptions import (
    ApiError,
    HTTPStatusError,
    NetworkError,
    ParseError,
    RateLimitError,
    RequestTimeoutError,
)
from src.sdk.common.http import HttpClient, RequestsHttpClient
from src.sdk.common.http_curl import CurlCffiHttpClient
from src.sdk.common.notification import (
    NotificationService,
    get_notifier,
    notify_on_error,
    send_normal_notification,
    send_warning_notification,
)

__all__ = [
    "HttpClientConfig",
    "ApiError",
    "HTTPStatusError",
    "NetworkError",
    "ParseError",
    "RateLimitError",
    "RequestTimeoutError",
    "HttpClient",
    "RequestsHttpClient",
    "CurlCffiHttpClient",
    "NotificationService",
    "get_notifier",
    "notify_on_error",
    "send_normal_notification",
    "send_warning_notification",
]
