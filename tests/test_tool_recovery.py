
from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, StepOutcome, ToolCall
from welvoxdive.tools import Tool, ToolError, ToolRegistry


def test_agent_recovers_from_tool_failure_using_alternative_tool():
    attempts = []

    def failing_tool(params):
        attempts.append("primary")
        raise ToolError("Primary source unavailable")

    def fallback_tool(params):
        attempts.append("fallback")
        return "Recovered data"

    registry = ToolRegistry()
    registry.register(
        Tool(
            "primary_reader",
            "Reads from the primary source.",
            ActionKind.READ_FILE,
            failing_tool,
        )
    )
    registry.register(
        Tool(
            "fallback_reader",
            "Reads from an alternative source.",
            ActionKind.READ_FILE,
            fallback_tool,
        )
    )

    provider = MockProvider([
        ToolCall("primary_reader", {"path": "data.txt"}),
        ToolCall("fallback_reader", {"path": "backup.txt"}),
        FinalAnswer("Recovered successfully."),
    ])

    agent = Agent(
        provider,
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=lambda action: True,
    )

    result = agent.run("Read the data safely.")

    assert result.state is RunState.COMPLETED
    assert result.message == "Recovered successfully."
    assert attempts == ["primary", "fallback"]

    assert [step.outcome for step in result.steps] == [
        StepOutcome.FAILED,
        StepOutcome.DONE,
    ]

    assert "Primary source unavailable" in result.steps[0].output
    assert result.steps[1].output == "Recovered data"

    fallback_history = provider.calls[1].history
    assert len(fallback_history) == 1
    assert fallback_history[0].outcome is StepOutcome.FAILED
    assert "Primary source unavailable" in fallback_history[0].output


def test_agent_recovers_when_provider_selects_unknown_tool():
    attempts = []

    def fallback_tool(params):
        attempts.append("fallback")
        return "Fallback data found"

    registry = ToolRegistry()
    registry.register(
        Tool(
            "fallback_reader",
            "Reads from an alternative source.",
            ActionKind.READ_FILE,
            fallback_tool,
        )
    )

    provider = MockProvider([
        ToolCall("missing_reader", {"path": "data.txt"}),
        ToolCall("fallback_reader", {"path": "backup.txt"}),
        FinalAnswer("Recovered from the fallback."),
    ])

    agent = Agent(
        provider,
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=lambda action: True,
    )

    result = agent.run("Read the data safely.")

    assert result.state is RunState.COMPLETED
    assert result.message == "Recovered from the fallback."
    assert attempts == ["fallback"]

    assert [step.outcome for step in result.steps] == [
        StepOutcome.FAILED,
        StepOutcome.DONE,
    ]

    assert "missing_reader" in result.steps[0].output
    assert result.steps[1].output == "Fallback data found"

    fallback_history = provider.calls[1].history
    assert len(fallback_history) == 1
    assert fallback_history[0].outcome is StepOutcome.FAILED
    assert "missing_reader" in fallback_history[0].output
