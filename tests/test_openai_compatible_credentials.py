
import pytest

from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


SECRET = "sk-test-openai-compatible-123"
BASE_URL = "https://api.example.com/v1"


@pytest.mark.parametrize(
    "bad_key",
    [
        " leading",
        "trailing ",
        "internal space",
        "\t",
        "\n",
        "\r",
        "\x00",
        "\x7f",
    ],
)
def test_rejects_api_keys_with_whitespace_or_control_characters(
    bad_key,
):
    with pytest.raises(
        ValueError,
        match="whitespace or control characters",
    ):
        OpenAICompatibleProvider(
            BASE_URL,
            "test-model",
            f"valid{bad_key}key",
        )


def test_accepts_valid_api_key():
    provider = OpenAICompatibleProvider(
        BASE_URL,
        "test-model",
        SECRET,
    )

    assert provider._api_key == SECRET


def test_allows_missing_api_key():
    provider = OpenAICompatibleProvider(
        BASE_URL,
        "test-model",
    )

    assert provider._api_key is None


def test_rejects_non_string_api_key():
    with pytest.raises(ValueError, match="api_key"):
        OpenAICompatibleProvider(
            BASE_URL,
            "test-model",
            12345,
        )


def test_from_env_rejects_unsafe_api_key(monkeypatch):
    monkeypatch.setenv("MY_OPENAI_KEY", "unsafe\nkey")

    with pytest.raises(
        ValueError,
        match="whitespace or control characters",
    ):
        OpenAICompatibleProvider.from_env(
            "test-model",
            base_url=BASE_URL,
            api_key_env="MY_OPENAI_KEY",
        )


def test_from_env_accepts_valid_api_key(monkeypatch):
    monkeypatch.setenv("MY_OPENAI_KEY", SECRET)

    provider = OpenAICompatibleProvider.from_env(
        "test-model",
        base_url=BASE_URL,
        api_key_env="MY_OPENAI_KEY",
    )

    assert provider._api_key == SECRET
