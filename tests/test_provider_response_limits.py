import pytest

from welvoxdive.providers.anthropic import (
    AnthropicProvider,
    MAX_RESPONSE_BYTES as ANTHROPIC_MAX_BYTES,
)
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
    MAX_RESPONSE_BYTES as OPENAI_MAX_BYTES,
)
from welvoxdive.providers.base import ProviderError


class OversizedResponse:
    def read(self, size=-1):
        assert size > 0
        return b"x" * size

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def open(self, request, timeout):
        return OversizedResponse()


@pytest.mark.parametrize(
    "provider,patch_target,max_bytes",
    [
        (
            lambda: OpenAICompatibleProvider(
                "http://localhost:11434/v1",
                "test-model",
            ),
            "welvoxdive.providers.openai_compatible.build_provider_opener",
            OPENAI_MAX_BYTES,
        ),
        (
            lambda: AnthropicProvider(
                "claude-test",
                "test-secret",
            ),
            "welvoxdive.providers.anthropic.build_provider_opener",
            ANTHROPIC_MAX_BYTES,
        ),
    ],
)
def test_provider_rejects_oversized_response(
    monkeypatch,
    provider,
    patch_target,
    max_bytes,
):
    monkeypatch.setattr(
        patch_target,
        lambda **kwargs: FakeOpener(),
    )

    instance = provider()

    with pytest.raises(ProviderError, match="maximum allowed size"):
        if isinstance(instance, AnthropicProvider):
            instance._chat("system", [])
        else:
            instance._chat([])

    assert max_bytes == 1_048_576
