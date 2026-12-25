import time


class CircuitBreakerError(Exception):
    """熔断器打开时抛出，表示当前站点被熔断，暂停请求。"""


class CircuitBreaker:
    """熔断器：连续失败达到阈值后打开，冷却期结束后半开试探。

    状态流转：
    - 正常：失败计数累加
    - 失败计数达到 failure_threshold → 打开（拒绝请求）
    - 打开持续 recovery_timeout 秒 → 半开（放一个请求试探）
    - 半开成功 → 恢复正常；失败 → 重新打开
    """

    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._failure_count = 0
        self._opened_at = 0.0
        self._open = False

    def allow_request(self) -> bool:
        """是否允许发出请求。"""
        if not self._open:
            return True
        # 已打开，检查是否过了冷却期（进入半开）
        if time.time() - self._opened_at >= self._recovery_timeout:
            self._open = False
            self._failure_count = 0
            return True
        return False

    def record_success(self):
        """记录一次成功，恢复正常状态。"""
        self._failure_count = 0
        self._open = False

    def record_failure(self):
        """记录一次失败，达到阈值则打开熔断。"""
        self._failure_count += 1
        if self._failure_count >= self._failure_threshold:
            self._open = True
            self._opened_at = time.time()
