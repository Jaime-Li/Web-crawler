import os
import logging
from logging.handlers import RotatingFileHandler

_loggers = {}

def setup_logger(name = "douban", log_file = "error.log"):
    """
    - 同名 + 同 log_file 复用，避免重复添加 handler
    - 文件只记录 ERROR 及以上，按 10MB 轮转，保留 5 个备份
    - 控制台记录 INFO 及以上，格式简化
    """
    cache_key = f"{name}.{log_file}"
    if cache_key in _loggers:
        return _loggers[cache_key]

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    log_dir = os.path.join(project_root, 'log')

    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False    # 避免向 root logger 重复传播

    # 避免在已设置好的 logger 上重复添加 handler
    if not logger.handlers:
        # 文件 Handler：只记录 ERROR 和 CRITICAL
        file_path = os.path.join(log_dir, log_file)
        file_handler = RotatingFileHandler(
            file_path, maxBytes=10 * 1024 * 1024, backupCount=5, encoding='utf-8'
        )
        file_handler.setLevel(logging.ERROR)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # 控制台 Handler：INFO 及以上，简化格式
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter('%(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

    _loggers[cache_key] = logger
    return logger


def get_logger(name: str = "douban") -> logging.Logger:
    """获取一个 logger。

    传入子模块名（如 ``douban.http``）时，会返回主 logger 的子 logger，
    自动继承主 logger 的 handler 与级别，日志通过 ``%(name)s`` 区分来源。
    """
    setup_logger()
    return logging.getLogger(name)


logger = setup_logger()
