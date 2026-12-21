
import pytest

from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider
from welvoxdive.providers.base import ProviderError
from welvoxdive.recovery import RecoveryPolicy
from welvoxdive.tools import ToolRegistry


def test_default_retry_limit_is_two():
    policy = RecoveryPolicy()

    assert policy.max_provider_retries == 2
    assert policy.should_retry(ConnectionError("offline"), 0)
    assert policy.should_retry(ConnectionError("offline"), 1)
    assert not policy.should_retry(ConnectionError("offline"), 2)


@pytest.mark.parametrize("value", [-1, 6, True, 1.5, "2"])
def test_invalid_retry_limits_are_rejected(value):
    with pytest.raises(ValueError):
        RecoveryPolicy(max_provider_retries=value)


def test_zero_retries_disables_recovery():
    policy = RecoveryPolicy(max_provider_retries=0)

    assert not policy.should_retry(ConnectionError("offline"), 0)


def test_only_temporary_or_explicitly_retryable_errors_are_retried():
    policy = RecoveryPolicy()

    assert policy.should_retry(ConnectionError("offline"), 0)
    assert policy.should_retry(TimeoutError("timed out"), 0)
    assert policy.should_retry(
        ProviderError("rate limited", retryable=True),
        0,
    )

    assert not policy.should_retry(ValueError("invalid"), 0)
    assert not policy.should_retry(
        ProviderError("invalid response"),
        0,
    )


def test_invalid_error_and_retry_count_are_rejected():
    policy = RecoveryPolicy()

    with pytest.raises(TypeError):
        policy.should_retry("not an exception", 0)

    with pytest.raises(ValueError):
        policy.should_retry(ConnectionError("offline"), -1)

    with pytest.raises(ValueError):
        policy.should_retry(ConnectionError("offline"), True)


def test_temporary_provider_failure_then_success():
    class FlakyProvider(MockProvider):
        def __init__(self):
            super().__init__([FinalAnswer("Recovered.")])
            self.attempts = 0

        def next_step(self, goal, tools, history):
            self.attempts += 1

            if self.attempts == 1:
                raise ConnectionError("temporary network failure")

            return super().next_step(goal, tools, history)

    provider = FlakyProvider()
    events = []

    agent = Agent(
        provider,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.TRUSTED),
        on_event=events.append,
    )

    result = agent.run("Complete a simple task")

    assert result.state is RunState.COMPLETED
    assert result.message == "Recovered."
    assert provider.attempts == 2
    assert any(
        "retrying (1/2)" in event.message
        for event in events
    )


def test_exhausted_temporary_failures_end_with_error():
    class OfflineProvider(MockProvider):
        def __init__(self):
            super().__init__([])
            self.attempts = 0

        def next_step(self, goal, tools, history):
            self.attempts += 1
            raise ConnectionError("network unavailable")

    provider = OfflineProvider()

    agent = Agent(
        provider,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.TRUSTED),
        recovery_policy=RecoveryPolicy(max_provider_retries=2),
    )

    result = agent.run("Complete a task")

    assert result.state is RunState.ERROR
    assert "network unavailable" in result.message
    assert provider.attempts == 3


def test_permanent_provider_error_is_not_retried():
    class InvalidResponseProvider(MockProvider):
        def __init__(self):
            super().__init__([])
            self.attempts = 0

        def next_step(self, goal, tools, history):
            self.attempts += 1
            raise ProviderError("invalid response")

    provider = InvalidResponseProvider()

    agent = Agent(
        provider,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.TRUSTED),
    )

    result = agent.run("Complete a task")

    assert result.state is RunState.ERROR
    assert "invalid response" in result.message
    assert provider.attempts == 1


def test_zero_retry_configuration_attempts_provider_once():
    class OfflineProvider(MockProvider):
        def __init__(self):
            super().__init__([])
            self.attempts = 0

        def next_step(self, goal, tools, history):
            self.attempts += 1
            raise ConnectionError("offline")

    provider = OfflineProvider()

    agent = Agent(
        provider,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.TRUSTED),
        recovery_policy=RecoveryPolicy(max_provider_retries=0),
    )

    result = agent.run("Complete a task")

    assert result.state is RunState.ERROR
    assert provider.attempts == 1


def test_agent_rejects_invalid_recovery_policy():
    with pytest.raises(TypeError):
        Agent(
            MockProvider([FinalAnswer("Done.")]),
            ToolRegistry(),
            PermissionPolicy(PermissionLevel.TRUSTED),
            recovery_policy="invalid",
        )
