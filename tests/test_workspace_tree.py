import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_tree import (
    ABSOLUTE_MAX_DEPTH,
    ABSOLUTE_MAX_ENTRIES,
    create_workspace_tree_tool,
    get_workspace_tree,
    register_workspace_tree_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_tree_lists_files_and_directories(workspace):
    (workspace.root / "notes.txt").write_text("hello")
    (workspace.root / "projects").mkdir()
    (workspace.root / "projects" / "app.py").write_text("print('hello')")

    result = get_workspace_tree(workspace)

    assert "./" in result
    assert "notes.txt" in result
    assert "projects/" in result
    assert "app.py" in result


def test_tree_lists_nested_directories(workspace):
    nested = workspace.root / "one" / "two" / "three"
    nested.mkdir(parents=True)
    (nested / "file.txt").write_text("content")

    result = get_workspace_tree(workspace, max_depth=4)

    assert "one/" in result
    assert "two/" in result
    assert "three/" in result
    assert "file.txt" in result


def test_tree_respects_depth_limit(workspace):
    nested = workspace.root / "one" / "two" / "three"
    nested.mkdir(parents=True)
    (nested / "file.txt").write_text("content")

    result = get_workspace_tree(workspace, max_depth=2)

    assert "one/" in result
    assert "two/" in result
    assert "three/" not in result
    assert "file.txt" not in result


def test_tree_respects_entry_limit(workspace):
    for index in range(10):
        (workspace.root / f"file_{index}.txt").write_text("content")

    result = get_workspace_tree(workspace, max_entries=3)

    assert "entry limit reached" in result
    assert "Total entries shown:" not in result


def test_tree_supports_subdirectory(workspace):
    folder = workspace.root / "projects"
    folder.mkdir()
    (folder / "main.py").write_text("print('hello')")

    result = get_workspace_tree(
        workspace,
        relative_path="projects",
    )

    assert "projects/" in result
    assert "main.py" in result
    assert "other-folder" not in result


def test_tree_rejects_missing_directory(workspace):
    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, "missing")


def test_tree_rejects_file_as_root(workspace):
    (workspace.root / "notes.txt").write_text("hello")

    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, "notes.txt")


def test_tree_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, "../outside")


@pytest.mark.parametrize("depth", [0, -1, ABSOLUTE_MAX_DEPTH + 1])
def test_tree_rejects_invalid_depth(workspace, depth):
    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, max_depth=depth)


@pytest.mark.parametrize("limit", [0, -1, ABSOLUTE_MAX_ENTRIES + 1])
def test_tree_rejects_invalid_entry_limit(workspace, limit):
    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, max_entries=limit)


def test_tree_rejects_boolean_limits(workspace):
    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, max_depth=True)

    with pytest.raises(WorkspaceError):
        get_workspace_tree(workspace, max_entries=True)


def test_tree_handles_empty_directory(workspace):
    result = get_workspace_tree(workspace)

    assert "(empty directory)" in result


def test_tree_does_not_follow_symlinks(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")

    link = root / "linked-folder"

    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are unavailable.")

    workspace = Workspace(root)
    result = get_workspace_tree(workspace)

    assert "linked-folder [symlink]" in result
    assert "secret.txt" not in result


def test_tree_tool_is_read_only(workspace):
    tool = create_workspace_tree_tool(workspace)

    assert tool.name == "get_workspace_tree"
    assert tool.kind is ActionKind.READ_FILE


def test_tree_tool_runs(workspace):
    (workspace.root / "example.py").write_text("pass")

    tool = create_workspace_tree_tool(workspace)
    result = tool.run({})

    assert "example.py" in result


def test_register_tree_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_tree_tool(registry, workspace)

    assert tool.name == "get_workspace_tree"
    assert "get_workspace_tree" in registry
    assert len(registry) == 1


def test_register_tree_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_tree_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_tree_tool(registry, workspace)

    assert len(registry) == 1
