"""Tests for real-model provider selection."""

import importlib.util
from pathlib import Path

import pytest

from welvoxdive.providers import (
    AnthropicProvider,
    OpenAICompatibleProvider,
)


EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "try_real_model.py"
)

SPEC = importlib.util.spec_from_file_location(
    "try_real_model",
    EXAMPLE_PATH,
)

if SPEC is None or SPEC.loader is None:
    raise ImportError("Could not load examples/try_real_model.py")

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

create_provider = MODULE.create_provider


def test_default_provider_is_openai_compatible():
    provider = create_provider({
        "WELVOXDIVE_MODEL": "test-model",
    })

    assert isinstance(provider, OpenAICompatibleProvider)


def test_anthropic_provider_can_be_selected():
    provider = create_provider({
        "WELVOXDIVE_PROVIDER": "anthropic",
        "WELVOXDIVE_MODEL": "claude-test",
        "WELVOXDIVE_API_KEY": "test-key",
    })

    assert isinstance(provider, AnthropicProvider)


def test_anthropic_uses_default_endpoint():
    provider = create_provider({
        "WELVOXDIVE_PROVIDER": "anthropic",
        "WELVOXDIVE_MODEL": "claude-test",
        "WELVOXDIVE_API_KEY": "test-key",
    })

    assert provider._url == "https://api.anthropic.com/v1/messages"


def test_missing_model_is_rejected():
    with pytest.raises(ValueError, match="WELVOXDIVE_MODEL"):
        create_provider({})


def test_anthropic_requires_api_key():
    with pytest.raises(ValueError, match="WELVOXDIVE_API_KEY"):
        create_provider({
            "WELVOXDIVE_PROVIDER": "anthropic",
            "WELVOXDIVE_MODEL": "claude-test",
        })


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError, match="WELVOXDIVE_PROVIDER"):
        create_provider({
            "WELVOXDIVE_PROVIDER": "unknown",
            "WELVOXDIVE_MODEL": "test-model",
        })


def test_custom_anthropic_endpoint_is_used():
    provider = create_provider({
        "WELVOXDIVE_PROVIDER": "anthropic",
        "WELVOXDIVE_MODEL": "claude-test",
        "WELVOXDIVE_API_KEY": "test-key",
        "WELVOXDIVE_BASE_URL": "https://example.com/v1",
    })

    assert provider._url == "https://example.com/v1/messages"
