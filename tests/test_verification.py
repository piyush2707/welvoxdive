import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import Tool, ToolRegistry
from welvoxdive.verification import (
    ExpectedOutputVerifier,
    RequiredToolsVerifier,
)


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


def test_required_tool_verifier_accepts_success():
    verifier = RequiredToolsVerifier(["save_result"])
    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Done.")],
        verifier,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert result.verification.completed_tools == ("save_result",)


def test_required_tool_verifier_rejects_missing_tool():
    agent = make_agent(
        [FinalAnswer("Done.")],
        RequiredToolsVerifier(["save_result"]),
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.ERROR
    assert result.verification.missing_tools == ("save_result",)


def test_required_tool_verifier_rejects_failed_tool():
    def fail(params):
        raise RuntimeError("Storage unavailable")

    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Saved.")],
        RequiredToolsVerifier(["save_result"]),
        fail,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.ERROR
    assert result.verification.failed_tools == ("save_result",)


def test_required_tool_verifier_accepts_later_success():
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
        RequiredToolsVerifier(["save_result"]),
        fail_once,
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert len(result.steps) == 2


def test_required_tool_verifier_rejects_empty_list():
    with pytest.raises(ValueError):
        RequiredToolsVerifier([])


def test_required_tool_verifier_rejects_blank_name():
    with pytest.raises(ValueError):
        RequiredToolsVerifier(["save_result", " "])


def test_expected_output_verifier_accepts_matching_output():
    verifier = ExpectedOutputVerifier(
        {"save_result": "Saved: report.txt"}
    )
    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Report saved.")],
        verifier,
        lambda params: "Saved: report.txt successfully.",
    )

    result = agent.run("Save report.txt.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert result.verification.completed_tools == ("save_result",)


def test_expected_output_verifier_rejects_wrong_output():
    verifier = ExpectedOutputVerifier(
        {"save_result": "Saved: report.txt"}
    )
    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Report saved.")],
        verifier,
        lambda params: "Saved: draft.txt",
    )

    result = agent.run("Save report.txt.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert result.verification.failed_tools == ("save_result",)


def test_expected_output_verifier_rejects_missing_tool():
    verifier = ExpectedOutputVerifier(
        {"save_result": "Saved: report.txt"}
    )
    agent = make_agent(
        [FinalAnswer("Done.")],
        verifier,
    )

    result = agent.run("Save report.txt.")

    assert result.state is RunState.ERROR
    assert result.verification.missing_tools == ("save_result",)


def test_expected_output_verifier_requires_every_expectation():
    verifier = ExpectedOutputVerifier(
        {
            "save_result": "Saved",
            "send_result": "Sent",
        }
    )

    result = verifier.verify("Complete task.", [])

    assert not result.verified
    assert result.missing_tools == ("save_result", "send_result")


def test_expected_output_verifier_rejects_empty_mapping():
    with pytest.raises(ValueError):
        ExpectedOutputVerifier({})


@pytest.mark.parametrize(
    "expectations",
    [
        {"": "Saved"},
        {"save_result": ""},
        {"save_result": "   "},
    ],
)
def test_expected_output_verifier_rejects_blank_expectations(expectations):
    with pytest.raises(ValueError):
        ExpectedOutputVerifier(expectations)


def test_expected_output_matching_is_case_sensitive():
    verifier = ExpectedOutputVerifier({"save_result": "SAVED"})
    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Done.")],
        verifier,
        lambda params: "saved",
    )

    result = agent.run("Save the result.")

    assert result.state is RunState.ERROR


def test_agent_without_verifier_keeps_existing_behavior():
    agent = make_agent([FinalAnswer("Done.")], None)

    result = agent.run("Say hello.")

    assert result.state is RunState.COMPLETED
    assert result.verification is None


def test_verifier_exception_becomes_agent_error():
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
