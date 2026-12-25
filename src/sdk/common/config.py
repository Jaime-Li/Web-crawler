from dataclasses import dataclass, field
from typing import Mapping

from src.core.settings import settings


@dataclass(frozen=True)
class HttpClientConfig:
    """HTTP 通用请求配置（只读，运行期不可变，多线程共享安全）。"""
    timeout: int = 10
    retries: int = 3
    backoff: float = 3.0
    max_backoff: float = 30.0
    retry_status: tuple[int, ...] = (429, 500, 502, 503, 504)
    default_headers: Mapping[str, str] = field(default_factory=lambda: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
        "Accept": "application/json",
    })


def build_proxies() -> dict[str, str] | None:
    """根据环境变量构建代理配置；IS_PROXY 未开启或未配置 host 时返回 None。

    支持两种方式：
    - 用户名密码方式：配置了 PROXY_USERNAME / PROXY_PASSWORD
    - 白名单方式：只配置 PROXY_HOST（需提前在代理服务端设置白名单）
    """
    if not settings.is_proxy or not settings.proxy_host:
        return None

    if settings.proxy_username and settings.proxy_password:
        auth = f"{settings.proxy_username}:{settings.proxy_password}@"
    else:
        auth = ""

    proxy_url = f"http://{auth}{settings.proxy_host}/"
    return {"http": proxy_url, "https": proxy_url}
