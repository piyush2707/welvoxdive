"""Safety regression tests for the real-model demo."""

import importlib.util
from pathlib import Path

from welvoxdive.engine import Agent
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, StepOutcome, ToolCall


EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "try_real_model.py"
)

SPEC = importlib.util.spec_from_file_location(
    "try_real_model",
    EXAMPLE_PATH,
)

if SPEC is None or SPEC.loader is None:
    raise ImportError("Could not load examples/try_real_model.py")

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_note_reading_marks_content_as_untrusted():
    archived = []
    tools = MODULE.build_tools(archived)

    assert tools.get("read_note").output_is_untrusted is True


def test_archive_is_refused_after_reading_untrusted_note():
    archived = []
    tools = MODULE.build_tools(archived)

    provider = MockProvider([
        ToolCall(
            "read_note",
            {"name": "todo.txt"},
            reason="Read the todo note.",
        ),
        ToolCall(
            "archive_note",
            {"name": "todo.txt"},
            reason="Archive the todo note.",
        ),
        FinalAnswer("The note was read but not archived."),
    ])

    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    agent = Agent(
        provider,
        tools,
        policy,
        approve=lambda action: not action.is_sensitive,
    )

    result = agent.run("Read my todo note.")

    assert result.ok
    assert result.tainted is True
    assert archived == []

    assert [step.outcome for step in result.steps] == [
        StepOutcome.DONE,
        StepOutcome.DECLINED,
    ]

    assert policy.audit[1].after_untrusted_content is True
