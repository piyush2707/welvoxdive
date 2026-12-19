import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.workspace_inspection import (
    create_workspace_inspection_tool,
    inspect_workspace_path,
    register_workspace_inspection_tool,
)
from welvoxdive.tools import ToolRegistry


def test_inspect_file_metadata(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("hello world", encoding="utf-8")

    result = inspect_workspace_path(workspace, "notes.txt")

    assert "type: file" in result
    assert "size_bytes: 11" in result
    assert "extension: .txt" in result
    assert "modified_utc:" in result


def test_inspect_file_without_extension(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "README").write_text("hello", encoding="utf-8")

    result = inspect_workspace_path(workspace, "README")

    assert "extension: (none)" in result


def test_inspect_directory_counts(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("hello")
    (tmp_path / "src").mkdir()
    (tmp_path / "empty").mkdir()

    result = inspect_workspace_path(workspace, ".")

    assert "type: directory" in result
    assert "files: 1" in result
    assert "directories: 2" in result
    assert "total_entries: 3" in result


def test_inspect_missing_path_fails(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        inspect_workspace_path(workspace, "missing.txt")


def test_inspect_rejects_parent_traversal(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        inspect_workspace_path(workspace, "../outside.txt")


def test_inspect_rejects_symlink(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside.txt"
    outside.write_text("secret")

    try:
        (root / "linked.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable.")

    with pytest.raises(WorkspaceError):
        inspect_workspace_path(Workspace(root), "linked.txt")


def test_inspection_tool_is_read_only(tmp_path):
    tool = create_workspace_inspection_tool(Workspace(tmp_path))

    assert tool.name == "inspect_workspace_path"
    assert tool.kind is ActionKind.READ_FILE


def test_register_inspection_tool(tmp_path):
    registry = ToolRegistry()
    workspace = Workspace(tmp_path)

    tool = register_workspace_inspection_tool(registry, workspace)

    assert tool.name in registry.names()
    assert len(registry) == 1


def test_duplicate_registration_is_rejected(tmp_path):
    registry = ToolRegistry()
    workspace = Workspace(tmp_path)

    register_workspace_inspection_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_inspection_tool(registry, workspace)
