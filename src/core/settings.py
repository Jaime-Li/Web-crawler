import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录：src/core/settings.py -> core -> src -> 项目根
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(str(PROJECT_ROOT / ".env"))


class Settings:
    """应用环境配置，统一从环境变量读取（优先级：系统环境变量 > .env）。"""

    # 运行环境：DEV（开发，不自动迁移）/ PRO（生产，启动自动迁移）
    env: str = os.environ.get("ENV", "DEV").upper()

    # 企业微信机器人 Webhook Key
    weixin_webhook_key: str = os.environ.get("WEIXIN_WEBHOOK_KEY", "")
    # 企业微信 Webhook 基础地址
    weixin_webhook_url: str = os.environ.get(
        "WEIXIN_WEBHOOK_URL",
        "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=",
    )

    # 数据库配置（分字段，session 中拼 URL）
    db_host: str = os.environ.get("DB_HOST", "127.0.0.1")
    db_port: int = int(os.environ.get("DB_PORT", "3306"))
    db_user: str = os.environ.get("DB_USER", "root")
    db_password: str = os.environ.get("DB_PASSWORD", "")
    db_name: str = os.environ.get("DB_NAME", "douban")
    db_charset: str = os.environ.get("DB_CHARSET", "utf8mb4")

    # 代理配置（如快代理隧道；IS_PROXY=true 时走代理）
    is_proxy: bool = os.environ.get("IS_PROXY", "false").lower() == "true"
    proxy_host: str = os.environ.get("PROXY_HOST", "")
    proxy_username: str = os.environ.get("PROXY_USERNAME", "")
    proxy_password: str = os.environ.get("PROXY_PASSWORD", "")

    @property
    def auto_migrate(self) -> bool:
        """生产环境启动时自动执行数据库迁移。"""
        return self.env == "PRO"


settings = Settings()
