from src.core.settings import settings
from src.sdk.common.config import build_proxies


def test_disabled_returns_none(monkeypatch):
    monkeypatch.setattr(settings, "is_proxy", False)
    assert build_proxies() is None


def test_no_host_returns_none(monkeypatch):
    monkeypatch.setattr(settings, "is_proxy", True)
    monkeypatch.setattr(settings, "proxy_host", "")
    assert build_proxies() is None


def test_username_password(monkeypatch):
    monkeypatch.setattr(settings, "is_proxy", True)
    monkeypatch.setattr(settings, "proxy_host", "d806.kdltpspro.com:15818")
    monkeypatch.setattr(settings, "proxy_username", "user123")
    monkeypatch.setattr(settings, "proxy_password", "pwd456")

    proxies = build_proxies()
    expected = "http://user123:pwd456@d806.kdltpspro.com:15818/"
    assert proxies == {"http": expected, "https": expected}


def test_whitelist(monkeypatch):
    monkeypatch.setattr(settings, "is_proxy", True)
    monkeypatch.setattr(settings, "proxy_host", "d806.kdltpspro.com:15818")
    monkeypatch.setattr(settings, "proxy_username", "")
    monkeypatch.setattr(settings, "proxy_password", "")

    proxies = build_proxies()
    expected = "http://d806.kdltpspro.com:15818/"
    assert proxies == {"http": expected, "https": expected}
