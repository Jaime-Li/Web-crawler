from src.sdk.common.http import HttpClient


class FakeResp:
    def __init__(self, headers):
        self.headers = headers


def test_seconds_format():
    resp = FakeResp({"Retry-After": "120"})
    assert HttpClient._parse_retry_after(resp) == 120.0


def test_no_header_returns_none():
    resp = FakeResp({})
    assert HttpClient._parse_retry_after(resp) is None


def test_http_date_format():
    resp = FakeResp({"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"})
    result = HttpClient._parse_retry_after(resp)
    # 具体秒数取决于当前时间，只验证返回值是数字且 >= 0
    assert result is not None
    assert result >= 0


def test_invalid_format_returns_none():
    resp = FakeResp({"Retry-After": "not-a-valid-value"})
    assert HttpClient._parse_retry_after(resp) is None
