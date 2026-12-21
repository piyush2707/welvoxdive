
"""Tests for ModelRouter route explanations."""

import pytest

from welvoxdive.providers import FinalAnswer, Provider, ProviderError
from welvoxdive.providers.router import ModelRouter
from welvoxdive.providers.routing_config import (
    ModelRouteRule,
    ModelRoutingConfig,
)


class FakeProvider(Provider):
    def next_step(self, goal, tools, history):
        return FinalAnswer("Done")


def make_config_router():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule(
                "advanced",
                ("research", "complex"),
                priority=10,
            ),
        ),
    )

    return ModelRouter(
        {
            "fast": FakeProvider(),
            "advanced": FakeProvider(),
        },
        config=config,
    )


def test_router_explains_matching_route():
    router = make_config_router()

    result = router.explain_route("Research a complex topic")

    assert result == {
        "route": "advanced",
        "matched_keywords": ["research", "complex"],
        "priority": 10,
        "used_default": False,
    }


def test_router_explains_default_route():
    router = make_config_router()

    result = router.explain_route("Write a greeting")

    assert result == {
        "route": "fast",
        "matched_keywords": [],
        "priority": None,
        "used_default": True,
    }


def test_router_explanation_matches_selected_route():
    router = make_config_router()

    explanation = router.explain_route("Research this topic")

    assert explanation["route"] == "advanced"


def test_router_explanation_uses_highest_priority():
    config = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("standard", ("code",), priority=2),
            ModelRouteRule("advanced", ("code",), priority=8),
        ),
    )

    router = ModelRouter(
        {
            "fast": FakeProvider(),
            "standard": FakeProvider(),
            "advanced": FakeProvider(),
        },
        config=config,
    )

    result = router.explain_route("Write code")

    assert result["route"] == "advanced"
    assert result["priority"] == 8


def test_router_explanation_is_case_insensitive():
    router = make_config_router()

    result = router.explain_route("RESEARCH this topic")

    assert result["route"] == "advanced"
    assert result["matched_keywords"] == ["research"]


def test_custom_selector_router_does_not_claim_explanation():
    router = ModelRouter(
        {
            "fast": FakeProvider(),
            "advanced": FakeProvider(),
        },
        selector=lambda goal, tools, history: "fast",
    )

    with pytest.raises(ProviderError, match="ModelRoutingConfig"):
        router.explain_route("Write a greeting")


@pytest.mark.parametrize("goal", [None, 123, [], {}])
def test_router_explanation_rejects_invalid_goal(goal):
    router = make_config_router()

    with pytest.raises(TypeError, match="Goal must be a string"):
        router.explain_route(goal)
