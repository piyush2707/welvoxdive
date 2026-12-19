import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import Tool, ToolRegistry
from welvoxdive.verification import (
    EvidenceCheck,
    ExpectedOutputVerifier,
    IndependentEvidenceVerifier,
    RequiredToolsVerifier,
)


def make_agent(script, verifier, tool_function=None):
    registry = ToolRegistry()

    def run_tool(params):
        if tool_function is not None:
            return tool_function(params)
        return "Action completed."

    registry.register(
        Tool("save_result", "Save a test result.", ActionKind.CLICK, run_tool)
    )

    return Agent(
        MockProvider(script),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        verifier=verifier,
    )


def test_required_tool_verifier():
    verifier = RequiredToolsVerifier(["save_result"])
    result = verifier.verify("Save.", [])
    assert not result.verified
    assert result.missing_tools == ("save_result",)


def test_expected_output_verifier():
    verifier = ExpectedOutputVerifier({"save_result": "Saved"})
    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Done.")],
        verifier,
        lambda params: "Saved successfully",
    )
    result = agent.run("Save.")
    assert result.ok
    assert result.verification.verified


def test_independent_check_reads_actual_state():
    state = {"file": ""}

    def save(params):
        state["file"] = "Report contents"
        return "Action accepted"

    verifier = IndependentEvidenceVerifier({
        "save_result": EvidenceCheck(
            expected="Report contents",
            inspect=lambda: state["file"],
        )
    })

    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Saved.")],
        verifier,
        save,
    )

    result = agent.run("Save report.")
    assert result.ok
    assert result.verification.verified


def test_independent_check_rejects_false_success_message():
    state = {"file": ""}

    def pretend_to_save(params):
        return "Saved successfully"

    verifier = IndependentEvidenceVerifier({
        "save_result": EvidenceCheck(
            expected="Report contents",
            inspect=lambda: state["file"],
        )
    })

    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Saved.")],
        verifier,
        pretend_to_save,
    )

    result = agent.run("Save report.")
    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert result.verification.failed_tools == ("save_result",)


def test_independent_check_rejects_missing_tool():
    verifier = IndependentEvidenceVerifier({
        "save_result": EvidenceCheck("Report", lambda: "Report")
    })
    result = verifier.verify("Save.", [])
    assert result.missing_tools == ("save_result",)
    assert not result.verified


def test_independent_check_does_not_run_after_tool_failure():
    inspections = []

    def fail(params):
        raise RuntimeError("Save failed")

    verifier = IndependentEvidenceVerifier({
        "save_result": EvidenceCheck(
            "Report",
            lambda: inspections.append(True) or "Report",
        )
    })

    agent = make_agent(
        [ToolCall("save_result"), FinalAnswer("Saved.")],
        verifier,
        fail,
    )

    result = agent.run("Save report.")
    assert result.state is RunState.ERROR
    assert inspections == []


def test_independent_check_handles_inspector_exception():
    def broken_inspector():
        raise OSError("Cannot read file")

    verifier = IndependentEvidenceVerifier({
        "save_result": EvidenceCheck("Report", broken_inspector)
    })

    result = verifier.verify(
        "Save.",
        [
            __import__(
                "welvoxdive.providers",
                fromlist=["StepRecord", "StepOutcome"],
            ).StepRecord(
                ToolCall("save_result"),
                __import__(
                    "welvoxdive.providers",
                    fromlist=["StepOutcome"],
                ).StepOutcome.DONE,
                "Saved",
            )
        ],
    )

    assert not result.verified
    assert result.failed_tools == ("save_result",)


def test_evidence_check_rejects_invalid_expected_text():
    with pytest.raises(ValueError):
        EvidenceCheck("", lambda: "anything")


def test_evidence_check_requires_callable():
    with pytest.raises(TypeError):
        EvidenceCheck("Report", None)


def test_independent_verifier_rejects_empty_checks():
    with pytest.raises(ValueError):
        IndependentEvidenceVerifier({})


def test_independent_verifier_rejects_wrong_check_type():
    with pytest.raises(TypeError):
        IndependentEvidenceVerifier({"save_result": "not a check"})


def test_agent_without_verifier_keeps_existing_behavior():
    agent = make_agent([FinalAnswer("Done.")], None)
    result = agent.run("Say hello.")
    assert result.ok
    assert result.verification is None


def test_verifier_exception_becomes_agent_error():
    class BrokenVerifier:
        def verify(self, goal, steps):
            raise RuntimeError("Verification service failed")

    agent = make_agent(
        [FinalAnswer("Done.")],
        BrokenVerifier(),
    )
    result = agent.run("Complete task.")
    assert result.state is RunState.ERROR
    assert "Verification service failed" in result.message
