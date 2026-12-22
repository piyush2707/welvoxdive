import io
import urllib.error

import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


SECRET = "test-secret"


class TrackingBody(io.BytesIO):
    def __init__(self, content):
        super().__init__(content)
        self.read_sizes = []

    def read(self, size=-1):
        self.read_sizes.append(size)
        return super().read(size)


class ErrorOpener:
    def __init__(self, status, body):
        self.status = status
        self.body = body

    def open(self, request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            self.status,
            "Test error",
            {},
            self.body,
        )


@pytest.mark.parametrize(
    "provider_type,patch_target",
    [
        (
            "openai",
            "welvoxdive.providers.openai_compatible.build_provider_opener",
        ),
        (
            "anthropic",
            "welvoxdive.providers.anthropic.build_provider_opener",
        ),
    ],
)
@pytest.mark.parametrize(
    "status,retryable",
    [
        (400, False),
        (429, True),
    ],
)
def test_provider_redacts_and_bounds_http_error_details(
    monkeypatch,
    provider_type,
    patch_target,
    status,
    retryable,
):
    body = TrackingBody(
        (
            f"Provider rejected key {SECRET}. "
            + ("x" * 1000)
        ).encode("utf-8")
    )

    monkeypatch.setattr(
        patch_target,
        lambda **kwargs: ErrorOpener(status, body),
    )

    if provider_type == "openai":
        provider = OpenAICompatibleProvider(
            "http://localhost:11434/v1",
            "test-model",
            api_key=SECRET,
        )
        call = lambda: provider._chat([
            {"role": "user", "content": "Hello"}
        ])
    else:
        provider = AnthropicProvider(
            "claude-test",
            SECRET,
        )
        call = lambda: provider._chat(
            "system",
            [{"role": "user", "content": "Hello"}],
        )

    with pytest.raises(ProviderError) as captured:
        call()

    message = str(captured.value)

    assert SECRET not in message
    assert "[REDACTED]" in message
    assert f"HTTP {status}" in message
    assert captured.value.retryable is retryable
    assert body.read_sizes == [300]
