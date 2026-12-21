
"""Integration tests for declarative ModelRouter configuration."""

import json

import pytest

from welvoxdive.providers import FinalAnswer, Provider
from welvoxdive.providers.router import ModelRouter
from welvoxdive.providers.routing_config import (
    ModelRouteRule,
    ModelRoutingConfig,
)


class FakeProvider(Provider):
    def __init__(self, message):
        self.message = message
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1
        return FinalAnswer(self.message)


def test_config_routes_matching_task_to_correct_provider():
    fast = FakeProvider("Fast response")
    advanced = FakeProvider("Advanced response")

    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("advanced", ("complex", "research")),
        ),
    )

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=config,
    )

    result = router.next_step("Research a complex topic", [], [])

    assert result == FinalAnswer("Advanced response")
    assert fast.calls == 0
    assert advanced.calls == 1


def test_config_uses_default_route_for_unmatched_task():
    fast = FakeProvider("Fast response")
    advanced = FakeProvider("Advanced response")

    config = ModelRoutingConfig(
        default_route="fast",
        rules=(ModelRouteRule("advanced", ("complex",)),),
    )

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=config,
    )

    result = router.next_step("Write a short greeting", [], [])

    assert result == FinalAnswer("Fast response")
    assert fast.calls == 1
    assert advanced.calls == 0


def test_config_uses_highest_priority_matching_rule():
    fast = FakeProvider("Fast response")
    standard = FakeProvider("Standard response")
    advanced = FakeProvider("Advanced response")

    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("standard", ("code",), priority=1),
            ModelRouteRule("advanced", ("code",), priority=10),
        ),
    )

    router = ModelRouter(
        {
            "fast": fast,
            "standard": standard,
            "advanced": advanced,
        },
        config=config,
    )

    result = router.next_step("Write code", [], [])

    assert result == FinalAnswer("Advanced response")
    assert fast.calls == 0
    assert standard.calls == 0
    assert advanced.calls == 1


def test_config_rejects_unknown_default_route():
    config = ModelRoutingConfig("missing", ())

    with pytest.raises(ValueError, match="unknown routes"):
        ModelRouter(
            {
                "fast": FakeProvider("Fast"),
                "advanced": FakeProvider("Advanced"),
            },
            config=config,
        )


def test_config_rejects_unknown_rule_route():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(ModelRouteRule("missing", ("complex",)),),
    )

    with pytest.raises(ValueError, match="unknown routes"):
        ModelRouter(
            {
                "fast": FakeProvider("Fast"),
                "advanced": FakeProvider("Advanced"),
            },
            config=config,
        )


def test_router_rejects_both_selector_and_config():
    config = ModelRoutingConfig("fast", ())

    with pytest.raises(ValueError, match="exactly one"):
        ModelRouter(
            {
                "fast": FakeProvider("Fast"),
                "advanced": FakeProvider("Advanced"),
            },
            selector=lambda goal, tools, history: "fast",
            config=config,
        )


def test_router_rejects_neither_selector_nor_config():
    with pytest.raises(ValueError, match="exactly one"):
        ModelRouter(
            {
                "fast": FakeProvider("Fast"),
                "advanced": FakeProvider("Advanced"),
            }
        )


def test_config_routing_does_not_call_unselected_provider():
    fast = FakeProvider("Fast response")
    advanced = FakeProvider("Advanced response")

    config = ModelRoutingConfig(
        default_route="fast",
        rules=(ModelRouteRule("advanced", ("complex",)),),
    )

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=config,
    )

    router.next_step("A simple task", [], [])

    assert fast.calls == 1
    assert advanced.calls == 0


def test_json_loaded_config_routes_to_correct_provider():
    fast = FakeProvider("Fast response")
    advanced = FakeProvider("Advanced response")

    original = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule(
                "advanced",
                ("research", "complex"),
                priority=10,
            ),
        ),
    )

    encoded = json.dumps(original.to_dict())
    decoded = json.loads(encoded)
    restored = ModelRoutingConfig.from_dict(decoded)

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=restored,
    )

    result = router.next_step("Research a complex topic", [], [])

    assert result == FinalAnswer("Advanced response")
    assert fast.calls == 0
    assert advanced.calls == 1


def test_json_loaded_config_preserves_default_route():
    fast = FakeProvider("Fast response")
    advanced = FakeProvider("Advanced response")

    original = ModelRoutingConfig(
        default_route="fast",
        rules=(ModelRouteRule("advanced", ("complex",)),),
    )

    restored = ModelRoutingConfig.from_dict(
        json.loads(json.dumps(original.to_dict()))
    )

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=restored,
    )

    result = router.next_step("Write a greeting", [], [])

    assert result == FinalAnswer("Fast response")
    assert fast.calls == 1
    assert advanced.calls == 0
