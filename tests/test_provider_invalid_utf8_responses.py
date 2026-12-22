import pytest

from welvoxdive.providers import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import OpenAICompatibleProvider


class FakeResponse:
    def read(self, size=-1):
        payload = b"\xff\xfe\xfa"
        return payload[:size] if size >= 0 else payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def open(self, request, timeout):
        return FakeResponse()


@pytest.mark.parametrize(
    "provider,patch_target,call_method",
    [
        (
            lambda: OpenAICompatibleProvider(
                "http://localhost:11434/v1",
                "test-model",
            ),
            "welvoxdive.providers.openai_compatible.build_provider_opener",
            lambda p: p._chat([]),
        ),
        (
            lambda: AnthropicProvider("claude-test", "test-secret"),
            "welvoxdive.providers.anthropic.build_provider_opener",
            lambda p: p._chat("system", []),
        ),
    ],
)
def test_provider_rejects_invalid_utf8_response(
    monkeypatch,
    provider,
    patch_target,
    call_method,
):
    monkeypatch.setattr(
        patch_target,
        lambda **kwargs: FakeOpener(),
    )

    with pytest.raises(ProviderError):
        call_method(provider())
