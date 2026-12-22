import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


class NeverCalledOpener:
    def open(self, request, timeout):
        pytest.fail("Oversized request must not be sent")


@pytest.mark.parametrize("provider_type", ["openai", "anthropic"])
def test_provider_rejects_oversized_request(
    monkeypatch,
    provider_type,
):
    if provider_type == "openai":
        from welvoxdive.providers import openai_compatible

        monkeypatch.setattr(
            openai_compatible,
            "build_provider_opener",
            lambda **kwargs: NeverCalledOpener(),
        )

        provider = OpenAICompatibleProvider(
            "http://localhost:11434/v1",
            "test-model",
        )

        call = lambda: provider._chat([
            {"role": "user", "content": "x" * 1_100_000}
        ])

    else:
        from welvoxdive.providers import anthropic

        monkeypatch.setattr(
            anthropic,
            "build_provider_opener",
            lambda **kwargs: NeverCalledOpener(),
        )

        provider = AnthropicProvider(
            "claude-test",
            "test-secret",
        )

        call = lambda: provider._chat(
            "system",
            [{"role": "user", "content": "x" * 1_100_000}],
        )

    with pytest.raises(ProviderError, match="maximum allowed size"):
        call()
