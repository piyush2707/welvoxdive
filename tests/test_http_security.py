import urllib.request

from welvoxdive.providers.http_security import (
    NoRedirectHandler,
    build_provider_opener,
)


def test_redirect_handler_rejects_redirects():
    handler = NoRedirectHandler()

    result = handler.redirect_request(
        None,
        None,
        302,
        "Found",
        {},
        "https://unexpected.example.com/",
    )

    assert result is None


def test_provider_opener_disables_redirects():
    opener = build_provider_opener()

    assert any(
        isinstance(handler, NoRedirectHandler)
        for handler in opener.handlers
    )


def test_local_provider_opener_bypasses_proxies(monkeypatch):
    captured = {}

    def capture_handlers(*handlers):
        captured["handlers"] = handlers
        return object()

    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        capture_handlers,
    )

    build_provider_opener(local=True)

    proxy_handlers = [
        handler
        for handler in captured["handlers"]
        if isinstance(handler, urllib.request.ProxyHandler)
    ]

    assert len(proxy_handlers) == 1
    assert proxy_handlers[0].proxies == {}
