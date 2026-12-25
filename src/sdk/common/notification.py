import socket
from datetime import datetime
from typing import Optional

from src.sdk.common.config import HttpClientConfig
from src.sdk.common.exceptions import ApiError
from src.sdk.common.http import HttpClient, RequestsHttpClient
from src.core.settings import settings
from src.utils.logger import get_logger

logger = get_logger("douban.notification")


class NotificationService:
    """企业微信通知服务，发送普通通知和警告通知。

    复用 common.http.HttpClient 发请求（统一重试/日志/异常），
    webhook key 统一从 ``src.core.settings`` 读取环境变量。
    """

    def __init__(
        self,
        http_client: Optional[HttpClient] = None,
        service_name: str = "Douban Crawler Service",
    ) -> None:
        self._http_client = http_client or RequestsHttpClient(HttpClientConfig())
        self.service_name = service_name
        self.weixin_url = settings.weixin_webhook_url
        self.bot_key = settings.weixin_webhook_key
        if not self.bot_key:
            print("未配置环境变量 WEIXIN_WEBHOOK_KEY，企业微信通知不可用")

        # hostname/IP 只在初始化时解析一次，避免每次发送重复做 socket 调用
        self._hostname = socket.gethostname()
        try:
            self._ip_address = socket.gethostbyname(self._hostname)
        except OSError:
            self._ip_address = "unknown"

    def send_normal_notification(self, title: str, content: str) -> bool:
        """发送普通通知。"""
        message = self._format_message(
            level_title="[通知]",
            level_value="NORMAL",
            title=title,
            content=content,
        )
        return self._send_weixin_text_message(message, title=title)

    def send_warning_notification(self, title: str, content: str) -> bool:
        """发送警告通知。"""
        message = self._format_message(
            level_title="[警告]",
            level_value="WARNING",
            title=title,
            content=content,
        )
        return self._send_weixin_text_message(message, title=title)

    def _send_weixin_text_message(self, content: str, title: str = "") -> bool:
        if not self.bot_key:
            logger.warning("企业微信 bot key 为空，跳过发送: %s", title)
            return False

        url = f"{self.weixin_url}{self.bot_key}"
        payload = {"msgtype": "text", "text": {"content": content}}

        try:
            resp = self._http_client.request("POST", url, json=payload)
        except ApiError as exc:
            logger.warning("企业微信消息发送失败: %s", exc)
            return False

        # 企业微信 webhook 即使 HTTP 200，body 里 errcode 也可能非 0（key 失效、
        # 频率限制等），必须检查 errcode 才算成功。
        try:
            body = resp.json()
        except ValueError:
            logger.warning("企业微信响应非 JSON: %s", resp.text[:200])
            return False

        errcode = body.get("errcode")
        if errcode == 0:
            print("企业微信消息发送成功: %s", title)
            return True

        logger.warning(
            "企业微信返回错误: errcode=%s errmsg=%s", errcode, body.get("errmsg")
        )
        return False

    def _format_message(
        self,
        level_title: str,
        level_value: str,
        title: str,
        content: str,
    ) -> str:
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return (
            f"{level_title}\n"
            f"Service : {self.service_name}\n"
            f"Host : {self._hostname} ({self._ip_address})\n"
            f"Severity : {level_value}\n"
            f"Title : {title}\n"
            f"Content : {content}\n"
            f"Time : {current_date}\n"
        )


# 全局单例实例
_global_notifier: Optional[NotificationService] = None


def get_notifier() -> NotificationService:
    """获取全局唯一的 NotificationService 实例。"""
    global _global_notifier
    if _global_notifier is None:
        _global_notifier = NotificationService()
    return _global_notifier


def notify_on_error(title: str, raise_exc: bool = False):
    """
    异常捕获与告警装饰器。
    用法:
        @notify_on_error(title="Schedule Fetch Error")
        def my_function():
            pass
    """
    import functools
    import traceback

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_msg = f"Error in {func.__name__}: {e}\n\n{traceback.format_exc()}"
                print(error_msg)
                notifier = get_notifier()
                notifier.send_warning_notification(
                    title=title,
                    content=error_msg
                )
                if raise_exc:
                    raise

        return wrapper

    return decorator


def send_normal_notification(title: str, content: str) -> bool:
    return get_notifier().send_normal_notification(title, content)


def send_warning_notification(title: str, content: str) -> bool:
    return get_notifier().send_warning_notification(title, content)
