"""Tests for public provider package exports."""

from welvoxdive.providers import (
    AnthropicProvider,
    FallbackProvider,
    ModelRouteRule,
    ModelRouter,
    ModelRoutingConfig,
    __all__,
)
from welvoxdive.providers.anthropic import (
    AnthropicProvider as NativeAnthropicProvider,
)
from welvoxdive.providers.fallback import (
    FallbackProvider as NativeFallbackProvider,
)
from welvoxdive.providers.router import (
    ModelRouter as NativeModelRouter,
)
from welvoxdive.providers.routing_config import (
    ModelRouteRule as NativeModelRouteRule,
    ModelRoutingConfig as NativeModelRoutingConfig,
)


def test_anthropic_provider_is_publicly_importable():
    assert AnthropicProvider is NativeAnthropicProvider


def test_anthropic_provider_is_in_public_exports():
    assert "AnthropicProvider" in __all__


def test_fallback_provider_is_publicly_importable():
    assert FallbackProvider is NativeFallbackProvider


def test_fallback_provider_is_in_public_exports():
    assert "FallbackProvider" in __all__


def test_model_router_is_publicly_importable():
    assert ModelRouter is NativeModelRouter


def test_model_router_is_in_public_exports():
    assert "ModelRouter" in __all__


def test_model_route_rule_is_publicly_importable():
    assert ModelRouteRule is NativeModelRouteRule


def test_model_route_rule_is_in_public_exports():
    assert "ModelRouteRule" in __all__


def test_model_routing_config_is_publicly_importable():
    assert ModelRoutingConfig is NativeModelRoutingConfig


def test_model_routing_config_is_in_public_exports():
    assert "ModelRoutingConfig" in __all__
