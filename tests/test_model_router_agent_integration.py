"""Integration tests for ModelRouter inside the agent engine."""

from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, ModelRouter, Provider
from welvoxdive.tools import ToolRegistry


class FakeProvider(Provider):
    def __init__(self, message):
        self.message = message
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1
        return FinalAnswer(self.message)


def test_agent_uses_router_selected_provider():
    fast = FakeProvider("Fast model selected")
    advanced = FakeProvider("Advanced model selected")

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        selector=lambda goal, tools, history: (
            "advanced" if "complex" in goal.lower() else "fast"
        ),
    )

    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Complete a complex task")

    assert result.state is RunState.COMPLETED
    assert result.message == "Advanced model selected"
    assert fast.calls == 0
    assert advanced.calls == 1


def test_agent_router_selects_different_provider_for_simple_task():
    fast = FakeProvider("Fast model selected")
    advanced = FakeProvider("Advanced model selected")

    router = ModelRouter(
        {"fast": fast, "advanced": advanced},
        selector=lambda goal, tools, history: (
            "advanced" if "complex" in goal.lower() else "fast"
        ),
    )

    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Complete a simple task")

    assert result.state is RunState.COMPLETED
    assert result.message == "Fast model selected"
    assert fast.calls == 1
    assert advanced.calls == 0


def test_agent_router_receives_current_task_context():
    provider = FakeProvider("Task completed")
    received = {}

    def selector(goal, tools, history):
        received["goal"] = goal
        received["tools"] = tools
        received["history"] = history
        return "primary"

    router = ModelRouter(
        {"primary": provider, "backup": FakeProvider("Backup")},
        selector=selector,
    )

    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Inspect the project")

    assert result.state is RunState.COMPLETED
    assert received["goal"] == "Inspect the project"
    assert received["tools"] == ()
    assert received["history"] == ()


def test_agent_reports_unknown_model_route():
    router = ModelRouter(
        {
            "primary": FakeProvider("Primary"),
            "backup": FakeProvider("Backup"),
        },
        selector=lambda goal, tools, history: "missing",
    )

    agent = Agent(
        router,
        ToolRegistry(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Inspect the project")

    assert result.state is RunState.ERROR
    assert "unknown route" in result.message
