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


def test_local_provider_opener_bypasses_proxies():
    opener = build_provider_opener(local=True)

    assert any(
        isinstance(handler, NoRedirectHandler)
        for handler in opener.handlers
    )

    assert any(
        isinstance(handler, urllib.request.ProxyHandler)
        for handler in opener.handlers
    )
