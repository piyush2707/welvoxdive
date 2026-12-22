"""Integration tests for JSON routing with circuit-breaker fallback."""

from welvoxdive.providers import (
    CircuitBreakerProvider,
    FinalAnswer,
    FallbackProvider,
    ModelRouteRule,
    ModelRouter,
    ModelRoutingConfig,
    Provider,
    ProviderError,
)


class FakeProvider(Provider):
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1
        result = self.replies.pop(0)

        if isinstance(result, Exception):
            raise result

        return result


def build_router():
    primary = FakeProvider([
        ProviderError("Primary unavailable", retryable=True),
    ])
    backup = FakeProvider([
        FinalAnswer("Backup response"),
    ])
    advanced = FakeProvider([
        FinalAnswer("Advanced response"),
    ])

    breaker = CircuitBreakerProvider(
        primary,
        failure_threshold=1,
    )

    original_config = ModelRoutingConfig(
        default_route="simple",
        rules=(
            ModelRouteRule(
                route="advanced",
                keywords=("complex", "research"),
                priority=10,
            ),
        ),
    )

    restored_config = ModelRoutingConfig.from_json(
        original_config.to_json()
    )

    router = ModelRouter(
        {
            "simple": FallbackProvider([breaker, backup]),
            "advanced": advanced,
        },
        config=restored_config,
    )

    return router, breaker, primary, backup, advanced


def test_json_config_uses_backup_when_primary_circuit_opens():
    router, breaker, primary, backup, advanced = build_router()

    result = router.next_step("Write a simple greeting", [], [])

    assert result == FinalAnswer("Backup response")
    assert breaker.is_open is True
    assert primary.calls == 1
    assert backup.calls == 1
    assert advanced.calls == 0


def test_json_config_selects_advanced_route_without_calling_fallback():
    router, breaker, primary, backup, advanced = build_router()

    result = router.next_step("Research a complex system", [], [])

    assert result == FinalAnswer("Advanced response")
    assert breaker.is_open is False
    assert primary.calls == 0
    assert backup.calls == 0
    assert advanced.calls == 1


def test_json_config_keeps_default_route_after_serialization():
    router, breaker, primary, backup, advanced = build_router()

    explanation = router.explain_route("Write a simple greeting")

    assert explanation["route"] == "simple"
    assert explanation["used_default"] is True

    result = router.next_step("Write a simple greeting", [], [])

    assert result == FinalAnswer("Backup response")
    assert breaker.is_open is True
