"""Regression tests for Anthropic API endpoint URL validation."""

import pytest

from welvoxdive.providers.anthropic import AnthropicProvider


API_KEY = "sk-ant-test-secret"


@pytest.mark.parametrize(
    "base_url",
    [
        "http://example.com/v1",
        "https://",
        "https:///v1",
        "https://user:password@example.com/v1",
        "https://example.com/v1?token=secret",
        "https://example.com/v1#fragment",
        "https://example.com:0/v1",
        "https://example.com:65536/v1",
        "https://example.com:invalid/v1",
        "https://[invalid/v1",
        "https://example.com /v1",
        "https://example.com/\tv1",
        "https://example.com/\nv1",
    ],
)
def test_unsafe_or_malformed_base_urls_are_rejected(base_url):
    with pytest.raises(ValueError):
        AnthropicProvider(
            model="claude-test",
            api_key=API_KEY,
            base_url=base_url,
        )


def test_valid_custom_https_endpoint_is_accepted():
    instance = AnthropicProvider(
        model="claude-test",
        api_key=API_KEY,
        base_url="https://example.com:8443/v1",
    )

    assert instance._url == (
        "https://example.com:8443/v1/messages"
    )


def test_default_anthropic_endpoint_is_preserved():
    instance = AnthropicProvider(
        model="claude-test",
        api_key=API_KEY,
    )

    assert instance._url == (
        "https://api.anthropic.com/v1/messages"
    )
