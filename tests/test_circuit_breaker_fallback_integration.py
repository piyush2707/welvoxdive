
"""Integration tests for circuit breakers and fallback providers."""

import pytest

from welvoxdive.providers import (
    CircuitBreakerProvider,
    FinalAnswer,
    FallbackProvider,
    Provider,
    ProviderError,
)


class FakeProvider(Provider):
    def __init__(self, replies=None):
        self.replies = list(replies or [])
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1

        if not self.replies:
            return FinalAnswer("Success")

        result = self.replies.pop(0)

        if isinstance(result, Exception):
            raise result

        return result


def test_fallback_uses_backup_when_primary_circuit_opens():
    primary = FakeProvider([
        ProviderError("Primary unavailable", retryable=True),
    ])
    backup = FakeProvider([
        FinalAnswer("Backup response"),
        FinalAnswer("Backup still available"),
    ])

    breaker = CircuitBreakerProvider(
        primary,
        failure_threshold=1,
    )
    fallback = FallbackProvider([breaker, backup])

    first = fallback.next_step("Test", [], [])

    assert first == FinalAnswer("Backup response")
    assert breaker.is_open is True
    assert primary.calls == 1
    assert backup.calls == 1

    second = fallback.next_step("Test", [], [])

    assert second == FinalAnswer("Backup still available")
    assert primary.calls == 1
    assert backup.calls == 2


def test_reset_allows_primary_provider_to_be_used_again():
    primary = FakeProvider([
        ProviderError("Temporary failure", retryable=True),
        FinalAnswer("Primary recovered"),
    ])
    backup = FakeProvider([
        FinalAnswer("Backup response"),
    ])

    breaker = CircuitBreakerProvider(
        primary,
        failure_threshold=1,
    )
    fallback = FallbackProvider([breaker, backup])

    first = fallback.next_step("Test", [], [])

    assert first == FinalAnswer("Backup response")
    assert breaker.is_open is True

    breaker.reset()

    second = fallback.next_step("Test", [], [])

    assert second == FinalAnswer("Primary recovered")
    assert breaker.is_open is False
    assert primary.calls == 2
    assert backup.calls == 1


def test_non_retryable_primary_error_does_not_use_backup():
    primary = FakeProvider([
        ProviderError("Invalid request", retryable=False),
    ])
    backup = FakeProvider([
        FinalAnswer("Should not run"),
    ])

    breaker = CircuitBreakerProvider(primary)
    fallback = FallbackProvider([breaker, backup])

    with pytest.raises(ProviderError, match="Invalid request"):
        fallback.next_step("Test", [], [])

    assert primary.calls == 1
    assert backup.calls == 0
    assert breaker.is_open is False
