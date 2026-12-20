
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_diff import (
    DEFAULT_MAX_OUTPUT_LINES,
    MAX_DIFF_FILE_BYTES,
    MAX_OUTPUT_LINES,
    diff_workspace_files,
    create_workspace_diff_tool,
    register_workspace_diff_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_diff_shows_added_and_removed_lines(workspace):
    (workspace.root / "old.txt").write_text(
        "alpha\nbeta\n",
        encoding="utf-8",
    )
    (workspace.root / "new.txt").write_text(
        "alpha\ngamma\n",
        encoding="utf-8",
    )

    result = diff_workspace_files(
        workspace,
        "old.txt",
        "new.txt",
    )

    assert "-beta" in result
    assert "+gamma" in result
    assert "--- old.txt" in result
    assert "+++ new.txt" in result


def test_identical_files_report_no_differences(workspace):
    content = "alpha\nbeta\n"

    (workspace.root / "first.txt").write_text(content, encoding="utf-8")
    (workspace.root / "second.txt").write_text(content, encoding="utf-8")

    result = diff_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "Differences: none" in result


def test_diff_handles_empty_files(workspace):
    (workspace.root / "first.txt").write_text("", encoding="utf-8")
    (workspace.root / "second.txt").write_text("new line\n", encoding="utf-8")

    result = diff_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "+new line" in result


def test_diff_handles_unicode(workspace):
    (workspace.root / "first.txt").write_text("hello\n", encoding="utf-8")
    (workspace.root / "second.txt").write_text("नमस्ते\n", encoding="utf-8")

    result = diff_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "+नमस्ते" in result
    assert "-hello" in result


def test_diff_supports_zero_context_lines(workspace):
    (workspace.root / "first.txt").write_text(
        "one\ntwo\nthree\n",
        encoding="utf-8",
    )
    (workspace.root / "second.txt").write_text(
        "one\nchanged\nthree\n",
        encoding="utf-8",
    )

    result = diff_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
        context_lines=0,
    )

    assert "-two" in result
    assert "+changed" in result
    assert " one" not in result


def test_diff_output_is_bounded(workspace):
    first = "\n".join(f"old-{i}" for i in range(100))
    second = "\n".join(f"new-{i}" for i in range(100))

    (workspace.root / "first.txt").write_text(first, encoding="utf-8")
    (workspace.root / "second.txt").write_text(second, encoding="utf-8")

    result = diff_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
        max_output_lines=10,
    )

    assert "diff truncated" in result
    assert "additional lines omitted" in result


def test_diff_rejects_missing_file(workspace):
    (workspace.root / "first.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        diff_workspace_files(
            workspace,
            "first.txt",
            "missing.txt",
        )


def test_diff_rejects_directory(workspace):
    (workspace.root / "first.txt").write_text("hello", encoding="utf-8")
    (workspace.root / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        diff_workspace_files(
            workspace,
            "first.txt",
            "folder",
        )


def test_diff_rejects_unsafe_path(workspace):
    (workspace.root / "first.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        diff_workspace_files(
            workspace,
            "first.txt",
            "../outside.txt",
        )


def test_diff_rejects_binary_file(workspace):
    (workspace.root / "first.bin").write_bytes(b"hello\x00world")
    (workspace.root / "second.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError, match="Binary"):
        diff_workspace_files(
            workspace,
            "first.bin",
            "second.txt",
        )


def test_diff_rejects_invalid_utf8(workspace):
    (workspace.root / "first.bin").write_bytes(b"\xff\xfe")
    (workspace.root / "second.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError, match="UTF-8"):
        diff_workspace_files(
            workspace,
            "first.bin",
            "second.txt",
        )


def test_diff_rejects_oversized_file(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    workspace = Workspace(root)

    (root / "large.txt").write_bytes(b"x" * (MAX_DIFF_FILE_BYTES + 1))
    (root / "small.txt").write_text("small", encoding="utf-8")

    with pytest.raises(WorkspaceError, match="size limit"):
        diff_workspace_files(
            workspace,
            "large.txt",
            "small.txt",
        )


def test_diff_rejects_invalid_context_limit(workspace):
    (workspace.root / "first.txt").write_text("a", encoding="utf-8")
    (workspace.root / "second.txt").write_text("b", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        diff_workspace_files(
            workspace,
            "first.txt",
            "second.txt",
            context_lines=11,
        )


@pytest.mark.parametrize("value", [0, -1, MAX_OUTPUT_LINES + 1, True, 1.5])
def test_diff_rejects_invalid_output_limit(workspace, value):
    (workspace.root / "first.txt").write_text("a", encoding="utf-8")
    (workspace.root / "second.txt").write_text("b", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        diff_workspace_files(
            workspace,
            "first.txt",
            "second.txt",
            max_output_lines=value,
        )


def test_diff_does_not_modify_files(workspace):
    first = workspace.root / "first.txt"
    second = workspace.root / "second.txt"

    first.write_text("original\n", encoding="utf-8")
    second.write_text("updated\n", encoding="utf-8")

    diff_workspace_files(workspace, "first.txt", "second.txt")

    assert first.read_text(encoding="utf-8") == "original\n"
    assert second.read_text(encoding="utf-8") == "updated\n"


def test_diff_tool_is_read_only(workspace):
    tool = create_workspace_diff_tool(workspace)

    assert tool.name == "diff_workspace_files"
    assert tool.kind is ActionKind.READ_FILE


def test_diff_tool_runs(workspace):
    (workspace.root / "first.txt").write_text("old\n", encoding="utf-8")
    (workspace.root / "second.txt").write_text("new\n", encoding="utf-8")

    tool = create_workspace_diff_tool(workspace)

    result = tool.run({
        "first_path": "first.txt",
        "second_path": "second.txt",
    })

    assert "-old" in result
    assert "+new" in result


def test_register_diff_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_diff_tool(registry, workspace)

    assert tool.name == "diff_workspace_files"
    assert "diff_workspace_files" in registry
    assert len(registry) == 1


def test_register_diff_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_diff_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_diff_tool(registry, workspace)

    assert len(registry) == 1
