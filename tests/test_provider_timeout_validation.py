import pytest

from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


@pytest.mark.parametrize(
    "provider_factory",
    [
        lambda timeout: OpenAICompatibleProvider(
            "http://localhost:11434/v1",
            "test-model",
            timeout=timeout,
        ),
        lambda timeout: AnthropicProvider(
            "claude-test",
            "test-api-key",
            timeout=timeout,
        ),
    ],
)
@pytest.mark.parametrize(
    "timeout",
    [
        0,
        -1,
        True,
        float("nan"),
        float("inf"),
        float("-inf"),
        10**1000,
    ],
)
def test_providers_reject_invalid_timeout_values(
    provider_factory,
    timeout,
):
    with pytest.raises(ValueError):
        provider_factory(timeout)


@pytest.mark.parametrize(
    "provider_factory",
    [
        lambda timeout: OpenAICompatibleProvider(
            "http://localhost:11434/v1",
            "test-model",
            timeout=timeout,
        ),
        lambda timeout: AnthropicProvider(
            "claude-test",
            "test-api-key",
            timeout=timeout,
        ),
    ],
)
def test_providers_accept_valid_positive_timeout(provider_factory):
    provider = provider_factory(30)

    assert provider._timeout == 30.0
