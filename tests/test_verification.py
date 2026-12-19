import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import Tool, ToolRegistry
from welvoxdive.verification import RequiredToolsVerifier


def make_agent(script, verifier, tool_function=None):
    registry = ToolRegistry()

    def run_tool(params):
        if tool_function is not None:
            return tool_function(params)
        return "Action completed."

    registry.register(
        Tool(
            "save_result",
            "Save a test result.",
            ActionKind.CLICK,
            run_tool,
        )
    )

    return Agent(
        MockProvider(script),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        verifier=verifier,
    )


def test_verifier_accepts_successful_required_tool():
    verifier = RequiredToolsVerifier(["save_result"])
    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Done.")],
        verifier,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.COMPLETED
    assert result.ok
    assert result.verification is not None
    assert result.verification.verified
    assert result.verification.completed_tools == ("save_result",)


def test_verifier_rejects_failed_required_tool():
    verifier = RequiredToolsVerifier(["save_result"])

    def fail(params):
        raise RuntimeError("Storage unavailable")

    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Saved successfully.")],
        verifier,
        fail,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.ERROR
    assert not result.ok
    assert result.verification is not None
    assert not result.verification.verified
    assert result.verification.failed_tools == ("save_result",)


def test_verifier_rejects_required_tool_that_was_not_attempted():
    verifier = RequiredToolsVerifier(["save_result"])
    agent = make_agent(
        [FinalAnswer("Done.")],
        verifier,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.ERROR
    assert result.verification is not None
    assert result.verification.missing_tools == ("save_result",)


def test_verifier_accepts_later_success_after_an_earlier_failure():
    verifier = RequiredToolsVerifier(["save_result"])

    calls = {"count": 0}

    def fail_once(params):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("Temporary failure")
        return "Saved."

    agent = make_agent(
        [
            ToolCall("save_result"),
            ToolCall("save_result"),
            FinalAnswer("Done."),
        ],
        verifier,
        fail_once,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert len(result.steps) == 2


def test_verifier_checks_every_required_tool():
    verifier = RequiredToolsVerifier(["save_result", "send_result"])
    result = verifier.verify("Complete the task.", [])

    assert not result.verified
    assert result.missing_tools == ("save_result", "send_result")


def test_verifier_requires_at_least_one_tool():
    with pytest.raises(ValueError):
        RequiredToolsVerifier([])


def test_verifier_rejects_empty_tool_names():
    with pytest.raises(ValueError):
        RequiredToolsVerifier(["save_result", " "])


def test_agent_without_verifier_keeps_existing_behavior():
    agent = make_agent(
        [FinalAnswer("Done.")],
        verifier=None,
    )

    result = agent.run("Say hello.")

    assert result.state is RunState.COMPLETED
    assert result.verification is None


def test_verifier_failure_does_not_accept_final_answer():
    class BrokenVerifier:
        def verify(self, goal, steps):
            raise RuntimeError("Verification service failed")

    agent = make_agent(
        [FinalAnswer("Definitely done.")],
        BrokenVerifier(),
    )

    result = agent.run("Complete the task.")

    assert result.state is RunState.ERROR
    assert "Verification service failed" in result.message
