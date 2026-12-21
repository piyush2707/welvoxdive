"""Tests for public provider package exports."""

from welvoxdive.providers import AnthropicProvider
from welvoxdive.providers.anthropic import AnthropicProvider as NativeAnthropicProvider
from welvoxdive.providers import __all__


def test_anthropic_provider_is_publicly_importable():
    assert AnthropicProvider is NativeAnthropicProvider


def test_anthropic_provider_is_in_public_exports():
    assert "AnthropicProvider" in __all__
