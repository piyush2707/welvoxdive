
import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


@pytest.mark.parametrize("provider_type", ["openai", "anthropic"])
def test_provider_rejects_circular_request_data(
    monkeypatch,
    provider_type,
):
    circular_data = []
    circular_data.append(circular_data)

    def unexpected_request(*args, **kwargs):
        pytest.fail("Circular JSON request must not be sent")

    if provider_type == "openai":
        monkeypatch.setattr(
            "welvoxdive.providers.openai_compatible.build_provider_opener",
            unexpected_request,
        )

        provider = OpenAICompatibleProvider(
            "http://localhost:11434/v1",
            "test-model",
            extra_body={"metadata": circular_data},
        )

        call = lambda: provider._chat([
            {"role": "user", "content": "Hello"}
        ])

    else:
        monkeypatch.setattr(
            "welvoxdive.providers.anthropic.build_provider_opener",
            unexpected_request,
        )

        provider = AnthropicProvider(
            "claude-test",
            "test-api-key",
        )

        call = lambda: provider._chat(
            "Test system prompt",
            [
                {
                    "role": "user",
                    "content": circular_data,
                }
            ],
        )

    with pytest.raises(ProviderError, match="invalid JSON values"):
        call()
