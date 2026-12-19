
import pytest

from welvoxdive.providers import (
    LocalModelProvider,
    OpenAICompatibleProvider,
)


def test_local_provider_is_an_openai_compatible_provider():
    provider = LocalModelProvider(
        "http://localhost:11434/v1",
        "llama3",
    )

    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.name == "local"


def test_local_provider_does_not_use_an_api_key():
    provider = LocalModelProvider(
        "http://localhost:11434/v1",
        "llama3",
    )

    assert provider._api_key is None


def test_local_provider_accepts_loopback_ip():
    provider = LocalModelProvider(
        "http://127.0.0.1:11434/v1",
        "llama3",
    )

    assert provider._model == "llama3"


def test_local_provider_rejects_remote_hosts():
    with pytest.raises(ValueError, match="loopback"):
        LocalModelProvider(
            "http://example.com/v1",
            "llama3",
        )


def test_local_provider_rejects_invalid_url():
    with pytest.raises(ValueError):
        LocalModelProvider(
            "ftp://localhost/v1",
            "llama3",
        )


def test_local_provider_requires_model_name():
    with pytest.raises(ValueError, match="model"):
        LocalModelProvider(
            "http://localhost:11434/v1",
            " ",
        )


def test_ollama_factory_uses_default_endpoint():
    provider = LocalModelProvider.ollama("llama3")

    assert provider._model == "llama3"
    assert provider._url == (
        "http://localhost:11434/v1/chat/completions"
    )


def test_lm_studio_factory_uses_default_endpoint():
    provider = LocalModelProvider.lm_studio("local-model")

    assert provider._model == "local-model"
    assert provider._url == (
        "http://localhost:1234/v1/chat/completions"
    )


def test_local_provider_accepts_custom_endpoint():
    provider = LocalModelProvider.ollama(
        "llama3",
        base_url="http://127.0.0.1:9000/v1",
    )

    assert provider._url == (
        "http://127.0.0.1:9000/v1/chat/completions"
    )
