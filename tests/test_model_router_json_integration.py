
"""Integration tests for JSON-loaded model routing."""

from welvoxdive.providers import FinalAnswer, Provider
from welvoxdive.providers.router import ModelRouter
from welvoxdive.providers.routing_config import ModelRoutingConfig


class FakeProvider(Provider):
    def __init__(self, message):
        self.message = message
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1
        return FinalAnswer(self.message)


def test_json_config_selects_correct_provider():
    fast = FakeProvider("Fast result")
    advanced = FakeProvider("Advanced result")

    config_json = """
    {
        "default_route": "fast",
        "rules": [
            {
                "route": "advanced",
                "keywords": ["research", "complex"],
                "priority": 10
            }
        ]
    }
    """

    config = ModelRoutingConfig.from_json(config_json)

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=config,
    )

    result = router.next_step("Research a complex topic", [], [])

    assert result == FinalAnswer("Advanced result")
    assert advanced.calls == 1
    assert fast.calls == 0


def test_json_config_uses_default_provider():
    fast = FakeProvider("Fast result")
    advanced = FakeProvider("Advanced result")

    config = ModelRoutingConfig.from_json(
        '{"default_route":"fast","rules":[{"route":"advanced","keywords":["research"]}]}'
    )

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=config,
    )

    result = router.next_step("Write a greeting", [], [])

    assert result == FinalAnswer("Fast result")
    assert fast.calls == 1
    assert advanced.calls == 0


def test_json_config_priority_controls_provider_selection():
    fast = FakeProvider("Fast result")
    standard = FakeProvider("Standard result")
    advanced = FakeProvider("Advanced result")

    config = ModelRoutingConfig.from_json(
        """
        {
            "default_route": "fast",
            "rules": [
                {
                    "route": "standard",
                    "keywords": ["code"],
                    "priority": 1
                },
                {
                    "route": "advanced",
                    "keywords": ["code"],
                    "priority": 20
                }
            ]
        }
        """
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

    assert result == FinalAnswer("Advanced result")
    assert advanced.calls == 1
    assert standard.calls == 0
    assert fast.calls == 0


def test_json_config_does_not_call_unselected_providers():
    fast = FakeProvider("Fast result")
    advanced = FakeProvider("Advanced result")

    config = ModelRoutingConfig.from_json(
        '{"default_route":"fast","rules":[{"route":"advanced","keywords":["research"]}]}'
    )

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        config=config,
    )

    router.next_step("Research this topic", [], [])

    assert advanced.calls == 1
    assert fast.calls == 0
