"""Integration tests for model routing, circuit breakers, and fallback."""

from welvoxdive.providers import (
    CircuitBreakerProvider,
    FinalAnswer,
    FallbackProvider,
    ModelRouter,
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


def test_router_uses_backup_when_selected_provider_circuit_opens():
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

    fallback = FallbackProvider([breaker, backup])

    router = ModelRouter(
        {
            "simple": fallback,
            "advanced": advanced,
        },
        selector=lambda goal, tools, history: "simple",
    )

    result = router.next_step("Simple task", [], [])

    assert result == FinalAnswer("Backup response")
    assert breaker.is_open is True
    assert primary.calls == 1
    assert backup.calls == 1
    assert advanced.calls == 0


def test_router_continues_using_backup_while_primary_circuit_is_open():
    primary = FakeProvider([
        ProviderError("Primary unavailable", retryable=True),
    ])
    backup = FakeProvider([
        FinalAnswer("First backup response"),
        FinalAnswer("Second backup response"),
    ])
    advanced = FakeProvider([
        FinalAnswer("Advanced response"),
    ])

    breaker = CircuitBreakerProvider(
        primary,
        failure_threshold=1,
    )

    router = ModelRouter(
        {
            "simple": FallbackProvider([breaker, backup]),
            "advanced": advanced,
        },
        selector=lambda goal, tools, history: "simple",
    )

    first = router.next_step("Simple task", [], [])
    second = router.next_step("Another simple task", [], [])

    assert first == FinalAnswer("First backup response")
    assert second == FinalAnswer("Second backup response")
    assert breaker.is_open is True
    assert primary.calls == 1
    assert backup.calls == 2
    assert advanced.calls == 0


def test_router_can_select_another_model_route_independently():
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

    router = ModelRouter(
        {
            "simple": FallbackProvider([breaker, backup]),
            "advanced": advanced,
        },
        selector=lambda goal, tools, history: "advanced",
    )

    result = router.next_step("Complex task", [], [])

    assert result == FinalAnswer("Advanced response")
    assert primary.calls == 0
    assert backup.calls == 0
    assert advanced.calls == 1
    assert breaker.is_open is False
