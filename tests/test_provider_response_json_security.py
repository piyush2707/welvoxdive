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
    "provider_factory,patch_target,call_method,payload",
    [
        (
            lambda: OpenAICompatibleProvider(
                "http://localhost:11434/v1",
                "test-model",
            ),
            "welvoxdive.providers.openai_compatible.build_provider_opener",
            lambda provider: provider._chat([]),
            b'{"choices":[],"choices":[]}',
        ),
        (
            lambda: AnthropicProvider("claude-test", "test-secret"),
            "welvoxdive.providers.anthropic.build_provider_opener",
            lambda provider: provider._chat("system", []),
            b'{"content":[],"content":[]}',
        ),
    ],
)
def test_provider_rejects_duplicate_response_keys(
    monkeypatch,
    provider_factory,
    patch_target,
    call_method,
    payload,
):
    monkeypatch.setattr(
        patch_target,
        lambda **kwargs: FakeOpener(payload),
    )

    with pytest.raises(ProviderError):
        call_method(provider_factory())


@pytest.mark.parametrize(
    "provider_factory,patch_target,call_method,payload",
    [
        (
            lambda: OpenAICompatibleProvider(
                "http://localhost:11434/v1",
                "test-model",
            ),
            "welvoxdive.providers.openai_compatible.build_provider_opener",
            lambda provider: provider._chat([]),
            b'{"choices":[],"extra":NaN}',
        ),
        (
            lambda: AnthropicProvider("claude-test", "test-secret"),
            "welvoxdive.providers.anthropic.build_provider_opener",
            lambda provider: provider._chat("system", []),
            b'{"content":[],"extra":Infinity}',
        ),
    ],
)
def test_provider_rejects_nonstandard_response_constants(
    monkeypatch,
    provider_factory,
    patch_target,
    call_method,
    payload,
):
    monkeypatch.setattr(
        patch_target,
        lambda **kwargs: FakeOpener(payload),
    )

    with pytest.raises(ProviderError):
        call_method(provider_factory())
