import pytest

from welvoxdive.providers import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import OpenAICompatibleProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self, size=-1):
        return self.payload[:size] if size >= 0 else self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, payload):
        self.payload = payload

    def open(self, request, timeout):
        return FakeResponse(self.payload)


@pytest.mark.parametrize(
    "provider,patch_target,call_method,payload",
    [
        (
            lambda: OpenAICompatibleProvider(
                "http://localhost:11434/v1",
                "test-model",
            ),
            "welvoxdive.providers.openai_compatible.build_provider_opener",
            lambda p: p._chat([]),
            (
                b'{"choices":[{"message":'
                b'{"content":"first","content":"second"}}]}'
            ),
        ),
        (
            lambda: AnthropicProvider("claude-test", "test-secret"),
            "welvoxdive.providers.anthropic.build_provider_opener",
            lambda p: p._chat("system", []),
            (
                b'{"content":[{"type":"text",'
                b'"text":"first","text":"second"}]}'
            ),
        ),
    ],
)
def test_provider_rejects_nested_duplicate_response_keys(
    monkeypatch,
    provider,
    patch_target,
    call_method,
    payload,
):
    monkeypatch.setattr(
        patch_target,
        lambda **kwargs: FakeOpener(payload),
    )

    with pytest.raises(ProviderError):
        call_method(provider())
