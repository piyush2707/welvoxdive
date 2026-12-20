import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_preview import (
    DEFAULT_MAX_LINES,
    MAX_PREVIEW_BYTES,
    MAX_PREVIEW_LINES,
    create_workspace_preview_tool,
    preview_workspace_file,
    register_workspace_preview_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_preview_shows_line_numbers(workspace):
    (workspace.root / "notes.txt").write_text(
        "first\nsecond\nthird\n",
        encoding="utf-8",
    )

    result = preview_workspace_file(workspace, "notes.txt")

    assert "0001 | first" in result
    assert "0002 | second" in result
    assert "0003 | third" in result


def test_preview_starts_at_requested_line(workspace):
    (workspace.root / "notes.txt").write_text(
        "one\ntwo\nthree\nfour\n",
        encoding="utf-8",
    )

    result = preview_workspace_file(
        workspace,
        "notes.txt",
        start_line=2,
        max_lines=2,
    )

    assert "0002 | two" in result
    assert "0003 | three" in result
    assert "0001 | one" not in result
    assert "0004 | four" not in result


def test_preview_respects_line_limit(workspace):
    (workspace.root / "notes.txt").write_text(
        "\n".join(f"line-{index}" for index in range(1, 10)),
        encoding="utf-8",
    )

    result = preview_workspace_file(
        workspace,
        "notes.txt",
        max_lines=3,
    )

    assert "line-1" in result
    assert "line-3" in result
    assert "line-4" not in result
    assert "additional lines omitted" in result


def test_preview_supports_last_line(workspace):
    (workspace.root / "notes.txt").write_text(
        "one\ntwo\nthree",
        encoding="utf-8",
    )

    result = preview_workspace_file(
        workspace,
        "notes.txt",
        start_line=3,
    )

    assert "0003 | three" in result


def test_preview_handles_empty_file(workspace):
    (workspace.root / "empty.txt").write_text("", encoding="utf-8")

    result = preview_workspace_file(workspace, "empty.txt")

    assert "(no lines in the requested range)" in result


def test_preview_handles_start_after_end(workspace):
    (workspace.root / "notes.txt").write_text("one\ntwo", encoding="utf-8")

    result = preview_workspace_file(
        workspace,
        "notes.txt",
        start_line=10,
    )

    assert "(no lines in the requested range)" in result


def test_preview_rejects_missing_file(workspace):
    with pytest.raises(WorkspaceError):
        preview_workspace_file(workspace, "missing.txt")


def test_preview_rejects_directory(workspace):
    (workspace.root / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        preview_workspace_file(workspace, "folder")


def test_preview_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        preview_workspace_file(workspace, "../outside.txt")


@pytest.mark.parametrize("start_line", [0, -1])
def test_preview_rejects_invalid_start_line(workspace, start_line):
    (workspace.root / "notes.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        preview_workspace_file(
            workspace,
            "notes.txt",
            start_line=start_line,
        )


def test_preview_rejects_boolean_start_line(workspace):
    (workspace.root / "notes.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        preview_workspace_file(
            workspace,
            "notes.txt",
            start_line=True,
        )


@pytest.mark.parametrize(
    "max_lines",
    [0, -1, MAX_PREVIEW_LINES + 1],
)
def test_preview_rejects_invalid_line_limit(workspace, max_lines):
    (workspace.root / "notes.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        preview_workspace_file(
            workspace,
            "notes.txt",
            max_lines=max_lines,
        )


def test_preview_rejects_boolean_line_limit(workspace):
    (workspace.root / "notes.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        preview_workspace_file(
            workspace,
            "notes.txt",
            max_lines=True,
        )


def test_preview_rejects_invalid_utf8(workspace):
    (workspace.root / "binary.dat").write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(WorkspaceError, match="UTF-8"):
        preview_workspace_file(workspace, "binary.dat")


def test_preview_enforces_byte_limit(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    workspace = Workspace(root, max_read_bytes=32)
    (root / "large.txt").write_text(
        "x" * 100,
        encoding="utf-8",
    )

    result = preview_workspace_file(workspace, "large.txt")

    assert "file preview truncated by byte limit" in result
    assert len(result) < 200


def test_preview_has_absolute_byte_cap(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    workspace = Workspace(root, max_read_bytes=MAX_PREVIEW_BYTES * 2)
    (root / "large.txt").write_text(
        "x" * (MAX_PREVIEW_BYTES + 100),
        encoding="utf-8",
    )

    result = preview_workspace_file(workspace, "large.txt")

    assert "file preview truncated by byte limit" in result


def test_preview_tool_is_read_only(workspace):
    tool = create_workspace_preview_tool(workspace)

    assert tool.name == "preview_workspace_file"
    assert tool.kind is ActionKind.READ_FILE


def test_preview_tool_runs(workspace):
    (workspace.root / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    tool = create_workspace_preview_tool(workspace)
    result = tool.run({"path": "main.py"})

    assert "print('hello')" in result


def test_preview_tool_uses_default_line_limit(workspace):
    (workspace.root / "notes.txt").write_text(
        "\n".join(f"line-{index}" for index in range(DEFAULT_MAX_LINES + 2)),
        encoding="utf-8",
    )

    tool = create_workspace_preview_tool(workspace)
    result = tool.run({"path": "notes.txt"})

    assert "additional lines omitted" in result


def test_register_preview_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_preview_tool(registry, workspace)

    assert tool.name == "preview_workspace_file"
    assert "preview_workspace_file" in registry
    assert len(registry) == 1


def test_register_preview_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_preview_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_preview_tool(registry, workspace)

    assert len(registry) == 1
