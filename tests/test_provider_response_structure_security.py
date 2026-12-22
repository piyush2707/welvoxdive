import json

import pytest

from welvoxdive.providers import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import OpenAICompatibleProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def read(self, size=-1):
        return self.payload[:size] if size >= 0 else self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, payload):
        self.response = FakeResponse(payload)

    def open(self, request, timeout):
        return self.response


@pytest.mark.parametrize(
    "payload",
    [
        [],
        "not-an-object",
        None,
        42,
        {},
        {"choices": "invalid"},
        {"choices": []},
        {"choices": [None]},
        {"choices": [{}]},
        {"choices": [{"message": None}]},
        {"choices": [{"message": {"content": []}}]},
    ],
)
def test_openai_provider_rejects_invalid_response_structures(
    monkeypatch,
    payload,
):
    monkeypatch.setattr(
        "welvoxdive.providers.openai_compatible.build_provider_opener",
        lambda **kwargs: FakeOpener(payload),
    )

    provider = OpenAICompatibleProvider(
        "http://localhost:11434/v1",
        "test-model",
    )

    with pytest.raises(ProviderError):
        provider._chat([])


@pytest.mark.parametrize(
    "payload",
    [
        [],
        "not-an-object",
        None,
        42,
        {},
        {"content": "invalid"},
        {"content": [None]},
        {"content": [{}]},
        {"content": [{"type": "text", "text": None}]},
        {"content": [{"type": "text", "text": 123}]},
    ],
)
def test_anthropic_provider_rejects_invalid_response_structures(
    monkeypatch,
    payload,
):
    monkeypatch.setattr(
        "welvoxdive.providers.anthropic.build_provider_opener",
        lambda **kwargs: FakeOpener(payload),
    )

    provider = AnthropicProvider("claude-test", "test-secret")

    with pytest.raises(ProviderError):
        provider._chat("system", [])
