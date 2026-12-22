
"""Agent integration tests for the complete workspace toolkit."""

from welvoxdive.engine import Agent, RunState
from welvoxdive.filesystem import Workspace
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_toolkit import register_workspace_toolkit


def build_agent(workspace, script, approve=None):
    registry = ToolRegistry()
    register_workspace_toolkit(registry, workspace)

    return Agent(
        MockProvider(script),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=approve,
    )


def test_agent_reads_workspace_file_through_toolkit(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text(
        "WelvoxDive workspace integration",
        encoding="utf-8",
    )

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "read_workspace_file",
                {"path": "notes.txt"},
            ),
            FinalAnswer("File read successfully."),
        ],
    )

    result = agent.run("Read notes.txt")

    assert result.state is RunState.COMPLETED
    assert len(result.steps) == 1
    assert result.steps[0].outcome.value == "done"
    assert result.steps[0].output == "WelvoxDive workspace integration"
    assert result.tainted is True


def test_agent_lists_workspace_directory_through_toolkit(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "first.txt").write_text("one")
    (tmp_path / "second.txt").write_text("two")
    (tmp_path / "documents").mkdir()

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "list_workspace_directory",
                {"path": "."},
            ),
            FinalAnswer("Directory listed successfully."),
        ],
    )

    result = agent.run("List the workspace")

    assert result.state is RunState.COMPLETED
    assert result.steps[0].outcome.value == "done"
    assert "first.txt" in result.steps[0].output
    assert "second.txt" in result.steps[0].output
    assert "documents" in result.steps[0].output


def test_agent_searches_workspace_files_through_toolkit(tmp_path):
    workspace = Workspace(tmp_path)

    (tmp_path / "notes.txt").write_text(
        "WelvoxDive makes desktop automation intelligent.",
        encoding="utf-8",
    )
    (tmp_path / "other.txt").write_text(
        "Nothing relevant here.",
        encoding="utf-8",
    )

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "search_workspace_files",
                {"query": "desktop automation"},
            ),
            FinalAnswer("Search completed successfully."),
        ],
    )

    result = agent.run("Search for desktop automation")

    assert result.state is RunState.COMPLETED
    assert len(result.steps) == 1
    assert result.steps[0].outcome.value == "done"
    assert "notes.txt:1" in result.steps[0].output
    assert "desktop automation" in result.steps[0].output


def test_agent_requires_approval_before_deleting_workspace_file(tmp_path):
    workspace = Workspace(tmp_path)
    target = tmp_path / "important.txt"
    target.write_text("Keep this file", encoding="utf-8")

    approval_requests = []

    def decline_approval(action):
        approval_requests.append(action)
        return False

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "delete_workspace_file",
                {"path": "important.txt"},
                reason="Delete important.txt",
            ),
            FinalAnswer("Deletion was not approved."),
        ],
        approve=decline_approval,
    )

    result = agent.run("Delete important.txt")

    assert result.state is RunState.COMPLETED
    assert len(approval_requests) == 1
    assert result.steps[0].outcome.value == "declined"
    assert target.exists()
    assert target.read_text(encoding="utf-8") == "Keep this file"
