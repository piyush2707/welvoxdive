
"""Tests for multi-provider fallback routing."""

import pytest

from welvoxdive.providers import (
    FinalAnswer,
    Provider,
    ProviderError,
)
from welvoxdive.providers.fallback import FallbackProvider


class FakeProvider(Provider):
    def __init__(self, name, reply=None, error=None):
        self.name = name
        self.reply = reply
        self.error = error
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1

        if self.error is not None:
            raise self.error

        return self.reply


def test_first_provider_is_used_when_successful():
    first = FakeProvider("first", reply=FinalAnswer("Done"))
    second = FakeProvider("second", reply=FinalAnswer("Backup"))

    router = FallbackProvider([first, second])

    result = router.next_step("Test", [], [])

    assert result == FinalAnswer("Done")
    assert first.calls == 1
    assert second.calls == 0


def test_retryable_error_uses_next_provider():
    first = FakeProvider(
        "first",
        error=ProviderError("Temporary failure", retryable=True),
    )
    second = FakeProvider("second", reply=FinalAnswer("Backup worked"))

    router = FallbackProvider([first, second])

    result = router.next_step("Test", [], [])

    assert result == FinalAnswer("Backup worked")
    assert first.calls == 1
    assert second.calls == 1


def test_non_retryable_error_does_not_use_fallback():
    first = FakeProvider(
        "first",
        error=ProviderError("Invalid request", retryable=False),
    )
    second = FakeProvider("second", reply=FinalAnswer("Backup"))

    router = FallbackProvider([first, second])

    with pytest.raises(ProviderError, match="Invalid request"):
        router.next_step("Test", [], [])

    assert first.calls == 1
    assert second.calls == 0


def test_last_retryable_error_is_raised_when_all_fail():
    first = FakeProvider(
        "first",
        error=ProviderError("First failure", retryable=True),
    )
    second = FakeProvider(
        "second",
        error=ProviderError("Second failure", retryable=True),
    )

    router = FallbackProvider([first, second])

    with pytest.raises(ProviderError, match="Second failure"):
        router.next_step("Test", [], [])

    assert first.calls == 1
    assert second.calls == 1


def test_at_least_two_providers_are_required():
    with pytest.raises(ValueError, match="At least two"):
        FallbackProvider([
            FakeProvider("only")
        ])


def test_all_entries_must_be_providers():
    with pytest.raises(TypeError, match="Every fallback entry"):
        FallbackProvider([
            FakeProvider("valid"),
            object(),
        ])
