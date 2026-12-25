from src.sdk.common.circuit_breaker import CircuitBreaker


def test_initial_allows_request():
    cb = CircuitBreaker(failure_threshold=3)
    assert cb.allow_request() is True


def test_opens_after_threshold_failures():
    cb = CircuitBreaker(failure_threshold=3)
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is True  # 还没到阈值
    cb.record_failure()
    assert cb.allow_request() is False  # 达到阈值，熔断


def test_recovers_after_timeout():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.01)
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is False
    import time

    time.sleep(0.02)  # 超过冷却期
    assert cb.allow_request() is True  # 半开，允许试探


def test_success_resets_failure_count():
    cb = CircuitBreaker(failure_threshold=2)
    cb.record_failure()
    cb.record_success()  # 成功复位
    cb.record_failure()
    assert cb.allow_request() is True  # 失败计数被重置过，没到阈值
