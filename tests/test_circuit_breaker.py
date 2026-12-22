
"""Tests for provider circuit breaker protection."""

import pytest

from welvoxdive.providers import FinalAnswer, Provider, ProviderError
from welvoxdive.providers.circuit_breaker import CircuitBreakerProvider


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


def test_successful_call_returns_provider_reply():
    reply = FinalAnswer("Completed")
    provider = FakeProvider([reply])
    breaker = CircuitBreakerProvider(provider)

    result = breaker.next_step("Test", [], [])

    assert result == reply
    assert provider.calls == 1
    assert breaker.failure_count == 0
    assert breaker.is_open is False


def test_retryable_failure_increments_failure_count():
    provider = FakeProvider([
        ProviderError("Temporary failure", retryable=True)
    ])
    breaker = CircuitBreakerProvider(provider)

    with pytest.raises(ProviderError, match="Temporary failure"):
        breaker.next_step("Test", [], [])

    assert breaker.failure_count == 1
    assert breaker.is_open is False


def test_circuit_opens_at_failure_threshold():
    provider = FakeProvider([
        ProviderError("Failure one", retryable=True),
        ProviderError("Failure two", retryable=True),
        ProviderError("Failure three", retryable=True),
    ])
    breaker = CircuitBreakerProvider(
        provider,
        failure_threshold=3,
    )

    for message in ("Failure one", "Failure two", "Failure three"):
        with pytest.raises(ProviderError, match=message):
            breaker.next_step("Test", [], [])

    assert breaker.failure_count == 3
    assert breaker.is_open is True


def test_open_circuit_blocks_provider_calls():
    provider = FakeProvider([
        ProviderError("Failure", retryable=True),
        ProviderError("Failure", retryable=True),
    ])
    breaker = CircuitBreakerProvider(
        provider,
        failure_threshold=2,
    )

    for _ in range(2):
        with pytest.raises(ProviderError):
            breaker.next_step("Test", [], [])

    calls_before = provider.calls

    with pytest.raises(ProviderError, match="circuit is open"):
        breaker.next_step("Test", [], [])

    assert provider.calls == calls_before
    assert breaker.is_open is True


def test_reset_clears_failures_and_closes_circuit():
    provider = FakeProvider([
        ProviderError("Failure", retryable=True),
        ProviderError("Failure", retryable=True),
        FinalAnswer("Recovered"),
    ])
    breaker = CircuitBreakerProvider(
        provider,
        failure_threshold=2,
    )

    for _ in range(2):
        with pytest.raises(ProviderError):
            breaker.next_step("Test", [], [])

    assert breaker.is_open is True

    breaker.reset()

    assert breaker.failure_count == 0
    assert breaker.is_open is False

    result = breaker.next_step("Test", [], [])

    assert result == FinalAnswer("Recovered")
    assert provider.calls == 3


def test_success_resets_previous_failure_count():
    provider = FakeProvider([
        ProviderError("Temporary failure", retryable=True),
        FinalAnswer("Success"),
    ])
    breaker = CircuitBreakerProvider(provider)

    with pytest.raises(ProviderError):
        breaker.next_step("Test", [], [])

    assert breaker.failure_count == 1

    result = breaker.next_step("Test", [], [])

    assert result == FinalAnswer("Success")
    assert breaker.failure_count == 0


def test_non_retryable_failure_does_not_increment_count():
    provider = FakeProvider([
        ProviderError("Invalid request", retryable=False)
    ])
    breaker = CircuitBreakerProvider(provider)

    with pytest.raises(ProviderError, match="Invalid request"):
        breaker.next_step("Test", [], [])

    assert breaker.failure_count == 0
    assert breaker.is_open is False


def test_provider_must_be_provider_instance():
    with pytest.raises(TypeError, match="provider must be a Provider"):
        CircuitBreakerProvider(object())


@pytest.mark.parametrize(
    "threshold",
    [0, -1, True, False, 1.5, "3", None],
)
def test_failure_threshold_must_be_positive_integer(threshold):
    with pytest.raises(ValueError, match="positive integer"):
        CircuitBreakerProvider(
            FakeProvider(),
            failure_threshold=threshold,
        )


def test_custom_failure_threshold_is_preserved():
    breaker = CircuitBreakerProvider(
        FakeProvider(),
        failure_threshold=5,
    )

    assert breaker.failure_threshold == 5
