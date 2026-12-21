"""Integration tests for model routing combined with fallback."""

from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import (
    FinalAnswer,
    FallbackProvider,
    ModelRouter,
    Provider,
    ProviderError,
)
from welvoxdive.tools import ToolRegistry


class FakeProvider(Provider):
    def __init__(self, message=None, error=None):
        self.message = message
        self.error = error
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1

        if self.error is not None:
            raise self.error

        return FinalAnswer(self.message)


def test_selected_model_uses_fallback_after_retryable_failure():
    fast = FakeProvider(
        error=ProviderError("Fast model unavailable", retryable=True)
    )
    backup = FakeProvider(message="Backup completed task")
    advanced = FakeProvider(message="Advanced completed task")

    fallback = FallbackProvider([fast, backup])

    router = ModelRouter(
        {"simple": fallback, "advanced": advanced},
        selector=lambda goal, tools, history: "simple",
    )

    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Complete a simple task")

    assert result.state is RunState.COMPLETED
    assert result.message == "Backup completed task"
    assert fast.calls == 1
    assert backup.calls == 1
    assert advanced.calls == 0


def test_router_selects_advanced_model_without_fallback():
    fast = FakeProvider(message="Fast response")
    backup = FakeProvider(message="Backup response")
    advanced = FakeProvider(message="Advanced response")

    fallback = FallbackProvider([fast, backup])

    router = ModelRouter(
        {"simple": fallback, "advanced": advanced},
        selector=lambda goal, tools, history: "advanced",
    )

    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Complete a complex task")

    assert result.state is RunState.COMPLETED
    assert result.message == "Advanced response"
    assert fast.calls == 0
    assert backup.calls == 0
    assert advanced.calls == 1


def test_non_retryable_selected_model_error_does_not_use_fallback():
    primary = FakeProvider(
        error=ProviderError("Invalid request", retryable=False)
    )
    backup = FakeProvider(message="Should not run")

    fallback = FallbackProvider([primary, backup])

    router = ModelRouter(
        {"simple": fallback, "advanced": FakeProvider("Advanced")},
        selector=lambda goal, tools, history: "simple",
    )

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
