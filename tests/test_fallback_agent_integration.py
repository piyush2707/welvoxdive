
"""Integration tests for fallback routing inside the agent engine."""

from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import (
    FinalAnswer,
    FallbackProvider,
    Provider,
    ProviderError,
)
from welvoxdive.recovery import RecoveryPolicy
from welvoxdive.tools import ToolRegistry


class FakeProvider(Provider):
    def __init__(self, reply=None, error=None):
        self.reply = reply
        self.error = error
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1

        if self.error is not None:
            raise self.error

        return self.reply


def test_agent_completes_using_fallback_provider():
    primary = FakeProvider(
        error=ProviderError("Primary unavailable", retryable=True)
    )
    backup = FakeProvider(reply=FinalAnswer("Completed using backup"))

    router = FallbackProvider([primary, backup])
    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Complete a simple task")

    assert result.state is RunState.COMPLETED
    assert result.message == "Completed using backup"
    assert primary.calls == 1
    assert backup.calls == 1


def test_agent_stops_when_all_fallback_providers_fail():
    primary = FakeProvider(
        error=ProviderError("Primary unavailable", retryable=True)
    )
    backup = FakeProvider(
        error=ProviderError("Backup unavailable", retryable=True)
    )

    router = FallbackProvider([primary, backup])
    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
        recovery_policy=RecoveryPolicy(max_provider_retries=0),
    )

    result = agent.run("Complete a simple task")

    assert result.state is RunState.ERROR
    assert "Backup unavailable" in result.message
    assert primary.calls == 1
    assert backup.calls == 1


def test_agent_does_not_fallback_after_non_retryable_error():
    primary = FakeProvider(
        error=ProviderError("Invalid request", retryable=False)
    )
    backup = FakeProvider(reply=FinalAnswer("Should not run"))

    router = FallbackProvider([primary, backup])
    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Complete a simple task")

    assert result.state is RunState.ERROR
    assert "Invalid request" in result.message
    assert primary.calls == 1
    assert backup.calls == 0
