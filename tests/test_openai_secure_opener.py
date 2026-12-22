import json
import urllib.request

from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)
from welvoxdive.providers.http_security import NoRedirectHandler


class FakeResponse:
    def read(self, size=-1):
        return json.dumps({
            "choices": [
                {
                    "message": {
                        "content": (
                            '{"action":"answer","text":"Secure."}'
                        )
                    }
                }
            ]
        }).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self):
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return FakeResponse()


def test_openai_provider_uses_secure_opener(monkeypatch):
    captured = {}
    fake_opener = FakeOpener()

    def fake_build_opener(*handlers):
        captured["handlers"] = handlers
        return fake_opener

    monkeypatch.setattr(
        urllib.request,
        "build_opener",
        fake_build_opener,
    )

    provider = OpenAICompatibleProvider(
        "http://localhost:11434/v1",
        "test-model",
    )

    result = provider.next_step("Test security", [], [])

    assert result.text == "Secure."

    handlers = captured["handlers"]

    assert any(
        isinstance(handler, NoRedirectHandler)
        for handler in handlers
    )

    proxy_handlers = [
        handler
        for handler in handlers
        if isinstance(handler, urllib.request.ProxyHandler)
    ]

    assert len(proxy_handlers) == 1
    assert proxy_handlers[0].proxies == {}

    assert fake_opener.request is not None
    assert fake_opener.timeout == 60.0
