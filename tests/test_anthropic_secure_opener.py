import json
import urllib.request

from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.http_security import NoRedirectHandler


class FakeResponse:
    def read(self, size=-1):
        return json.dumps({
            "content": [
                {
                    "type": "text",
                    "text": '{"action":"answer","text":"Secure."}',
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


def test_anthropic_uses_no_redirect_opener(monkeypatch):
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

    provider = AnthropicProvider(
        model="claude-test",
        api_key="test-secret",
    )

    result = provider.next_step("Test security", [], [])

    assert result.text == "Secure."
    assert any(
        isinstance(handler, NoRedirectHandler)
        for handler in captured["handlers"]
    )
    assert fake_opener.request is not None
    assert fake_opener.timeout == 60.0
