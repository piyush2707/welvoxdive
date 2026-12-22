
import pytest

import welvoxdive.workspace_search as workspace_search_module
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, RunState
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_search import (
    create_workspace_search_tool,
    register_workspace_search_tool,
    search_workspace,
)


def test_search_finds_text_with_line_number(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text(
        "First line\nWelvoxDive is useful\nLast line",
        encoding="utf-8",
    )

    result = search_workspace(workspace, "welvoxdive")

    assert "notes.txt:2:" in result
    assert "WelvoxDive is useful" in result


def test_search_finds_filename(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "welvox-plan.txt").write_text("Nothing special")

    result = search_workspace(workspace, "welvox")

    assert "welvox-plan.txt" in result
    assert "filename match" in result


def test_search_is_case_insensitive(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("HELLO WORLD")

    assert "notes.txt:1:" in search_workspace(workspace, "hello")


def test_search_can_limit_to_subdirectory(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "one").mkdir()
    (tmp_path / "two").mkdir()
    (tmp_path / "one/a.txt").write_text("special word")
    (tmp_path / "two/b.txt").write_text("special word")

    result = search_workspace(workspace, "special", "one")

    assert "one/a.txt" in result
    assert "two/b.txt" not in result


def test_search_returns_no_matches(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("ordinary text")

    assert search_workspace(workspace, "missing") == "(no matches)"


def test_search_rejects_empty_query(tmp_path):
    with pytest.raises(WorkspaceError):
        search_workspace(Workspace(tmp_path), " ")


@pytest.mark.parametrize("limit", [0, -1, 101, True])
def test_search_rejects_invalid_result_limit(tmp_path, limit):
    with pytest.raises(WorkspaceError):
        search_workspace(
            Workspace(tmp_path),
            "hello",
            max_results=limit,
        )


def test_search_rejects_unsafe_directory(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        search_workspace(workspace, "hello", "../outside")


def test_search_skips_binary_files(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "binary.dat").write_bytes(b"\xff\xfe\xfd")

    assert search_workspace(workspace, "hello") == "(no matches)"


def test_search_skips_oversized_files(tmp_path):
    (tmp_path / "large.txt").write_text("needle " * 100)

    small_workspace = Workspace(tmp_path, max_read_bytes=10)

    assert search_workspace(small_workspace, "needle") == "(no matches)"


def test_search_skips_symlink_files(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside.txt"
    outside.write_text("secret needle")

    try:
        (root / "linked.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable.")

    result = search_workspace(Workspace(root), "needle")

    assert result == "(no matches)"


def test_search_result_limit_is_respected(tmp_path):
    workspace = Workspace(tmp_path)

    for index in range(5):
        (tmp_path / f"file{index}.txt").write_text("needle")

    result = search_workspace(workspace, "needle", max_results=2)

    assert len(result.splitlines()) == 2


def test_search_stops_after_maximum_files(tmp_path, monkeypatch):
    workspace = Workspace(tmp_path)

    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / name).write_text("ordinary content")

    monkeypatch.setattr(
        workspace_search_module,
        "MAX_SEARCH_FILES",
        2,
    )

    result = search_workspace(workspace, "missing")

    assert result == (
        "(no matches)\n"
        "(Search stopped after 2 files.)"
    )


def test_search_does_not_enter_directories_beyond_maximum_depth(
    tmp_path,
):
    workspace = Workspace(tmp_path)

    current = tmp_path

    for index in range(
        workspace_search_module.MAX_SEARCH_DEPTH + 1
    ):
        current = current / f"level{index}"
        current.mkdir()

    (current / "deep.txt").write_text(
        "hidden depth needle",
        encoding="utf-8",
    )

    result = search_workspace(workspace, "needle")

    assert result == "(no matches)"


def test_search_includes_files_at_maximum_depth(tmp_path):
    workspace = Workspace(tmp_path)

    current = tmp_path

    for index in range(workspace_search_module.MAX_SEARCH_DEPTH):
        current = current / f"level{index}"
        current.mkdir()

    (current / "boundary.txt").write_text(
        "depth boundary needle",
        encoding="utf-8",
    )

    result = search_workspace(workspace, "needle")

    assert "boundary.txt:1:" in result


def test_search_tool_is_read_only(tmp_path):
    workspace = Workspace(tmp_path)
    tool = create_workspace_search_tool(workspace)

    assert tool.name == "search_workspace_files"
    assert tool.kind is ActionKind.READ_FILE


def test_register_search_tool(tmp_path):
    registry = ToolRegistry()
    workspace = Workspace(tmp_path)

    tool = register_workspace_search_tool(registry, workspace)

    assert tool.name in registry.names()
    assert len(registry) == 1


def test_duplicate_registration_is_rejected(tmp_path):
    registry = ToolRegistry()
    workspace = Workspace(tmp_path)

    register_workspace_search_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_search_tool(registry, workspace)


def test_agent_can_search_workspace(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "project.txt").write_text("Project WelvoxDive")

    registry = ToolRegistry()
    register_workspace_search_tool(registry, workspace)

    agent = Agent(
        MockProvider([
            ToolCall(
                "search_workspace_files",
                {"query": "WelvoxDive"},
            ),
            FinalAnswer("Search complete."),
        ]),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
    )

    result = agent.run("Find WelvoxDive in the workspace.")

    assert result.state is RunState.COMPLETED
    assert "project.txt:1:" in result.steps[0].output
