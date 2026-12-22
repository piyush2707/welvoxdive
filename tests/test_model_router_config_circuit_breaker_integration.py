"""Integration tests for configured routing and circuit-breaker fallback."""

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


def test_configured_route_uses_backup_when_primary_circuit_opens():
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

    config = ModelRoutingConfig(
        default_route="simple",
        rules=(
            ModelRouteRule(
                route="advanced",
                keywords=("complex", "architecture"),
                priority=10,
            ),
        ),
    )

    router = ModelRouter(
        {
            "simple": FallbackProvider([breaker, backup]),
            "advanced": advanced,
        },
        config=config,
    )

    result = router.next_step("A simple task", [], [])

    assert result == FinalAnswer("Backup response")
    assert breaker.is_open is True
    assert primary.calls == 1
    assert backup.calls == 1
    assert advanced.calls == 0


def test_configured_advanced_route_bypasses_simple_fallback():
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

    config = ModelRoutingConfig(
        default_route="simple",
        rules=(
            ModelRouteRule(
                route="advanced",
                keywords=("complex",),
                priority=10,
            ),
        ),
    )

    router = ModelRouter(
        {
            "simple": FallbackProvider([breaker, backup]),
            "advanced": advanced,
        },
        config=config,
    )

    result = router.next_step("Build a complex system", [], [])

    assert result == FinalAnswer("Advanced response")
    assert primary.calls == 0
    assert backup.calls == 0
    assert advanced.calls == 1
    assert breaker.is_open is False
