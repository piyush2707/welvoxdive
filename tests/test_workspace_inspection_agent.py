"""Agent integration tests for read-only workspace inspection."""

from welvoxdive.engine import Agent, RunState
from welvoxdive.filesystem import Workspace
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_inspection import (
    register_workspace_inspection_tool,
)


def build_agent(workspace, script, level=PermissionLevel.TRUSTED):
    registry = ToolRegistry()
    register_workspace_inspection_tool(registry, workspace)

    policy = PermissionPolicy(level)

    agent = Agent(
        MockProvider(script),
        registry,
        policy,
    )

    return agent, policy


def test_agent_inspects_file_metadata_without_reading_content(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("Private file contents")

    agent, _ = build_agent(
        workspace,
        [
            ToolCall(
                "inspect_workspace_path",
                {"path": "notes.txt"},
            ),
            FinalAnswer("Inspection completed."),
        ],
    )

    result = agent.run("Inspect notes.txt")

    assert result.state is RunState.COMPLETED

    output = result.steps[0].output

    assert "type: file" in output
    assert "size_bytes: 21" in output
    assert "extension: .txt" in output
    assert "Private file contents" not in output


def test_agent_inspects_directory_counts(tmp_path):
    workspace = Workspace(tmp_path)

    (tmp_path / "first.txt").write_text("one")
    (tmp_path / "second.txt").write_text("two")
    (tmp_path / "folder").mkdir()

    agent, _ = build_agent(
        workspace,
        [
            ToolCall(
                "inspect_workspace_path",
                {"path": "."},
            ),
            FinalAnswer("Directory inspection completed."),
        ],
    )

    result = agent.run("Inspect the workspace root")

    assert result.state is RunState.COMPLETED

    output = result.steps[0].output

    assert "type: directory" in output
    assert "files: 2" in output
    assert "directories: 1" in output
    assert "total_entries: 3" in output


def test_chat_only_agent_cannot_inspect_workspace(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("Private data")

    agent, _ = build_agent(
        workspace,
        [
            ToolCall(
                "inspect_workspace_path",
                {"path": "notes.txt"},
            ),
            FinalAnswer("Inspection was restricted."),
        ],
        level=PermissionLevel.CHAT_ONLY,
    )

    result = agent.run("Inspect notes.txt")

    assert result.state is RunState.COMPLETED
    assert result.steps[0].outcome.value == "denied"
    assert result.steps[0].output != "Private data"
