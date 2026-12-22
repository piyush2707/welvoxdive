
"""Regression tests for Anthropic API-key validation."""

import pytest

from welvoxdive.providers.anthropic import AnthropicProvider


VALID_KEY = "sk-ant-test-secret"


@pytest.mark.parametrize(
    "api_key",
    [
        " key-with-leading-space",
        "key-with-trailing-space ",
        "key with internal space",
        "key\twith-tab",
        "key\nwith-newline",
        "key\rwith-carriage-return",
        "key\x00with-null",
        "key\x7fwith-delete",
    ],
)
def test_api_key_with_whitespace_or_control_characters_is_rejected(
    api_key,
):
    with pytest.raises(
        ValueError,
        match="whitespace or control characters",
    ):
        AnthropicProvider(
            model="claude-test",
            api_key=api_key,
        )


def test_valid_api_key_is_accepted():
    provider = AnthropicProvider(
        model="claude-test",
        api_key=VALID_KEY,
    )

    assert provider._api_key == VALID_KEY


def test_environment_api_key_is_validated(monkeypatch):
    monkeypatch.setenv(
        "ANTHROPIC_API_KEY",
        "key\nwith-newline",
    )

    with pytest.raises(
        ValueError,
        match="whitespace or control characters",
    ):
        AnthropicProvider.from_env("claude-test")
