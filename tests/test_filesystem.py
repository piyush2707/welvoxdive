
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import (
    Workspace,
    WorkspaceError,
    create_workspace_tools,
    register_workspace_tools,
)
from welvoxdive.tools import ToolRegistry


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_read_file(workspace):
    (workspace.root / "notes.txt").write_text("Hello WelvoxDive")
    assert workspace.read_text("notes.txt") == "Hello WelvoxDive"


def test_write_file(workspace):
    workspace.write_text("notes.txt", "New content")
    assert workspace.read_text("notes.txt") == "New content"


def test_write_creates_parent_directories(workspace):
    workspace.write_text("docs/phase2/notes.txt", "hello")
    assert workspace.read_text("docs/phase2/notes.txt") == "hello"


def test_list_directory(workspace):
    (workspace.root / "a.txt").write_text("A")
    (workspace.root / "folder").mkdir()

    result = workspace.list_directory(".")

    assert "file: a.txt" in result
    assert "directory: folder" in result


@pytest.mark.parametrize(
    "path",
    ["../secret.txt", "../../etc/passwd", "/etc/passwd"],
)
def test_rejects_unsafe_paths(workspace, path):
    with pytest.raises(WorkspaceError):
        workspace.resolve(path)


def test_rejects_empty_path(workspace):
    with pytest.raises(WorkspaceError):
        workspace.resolve(" ")


def test_rejects_symlink(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    outside = tmp_path / "outside.txt"
    outside.write_text("secret")

    link = root / "link.txt"

    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable on this platform.")

    with pytest.raises(WorkspaceError):
        Workspace(root).read_text("link.txt")


def test_rejects_oversized_file(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "large.txt").write_text("123456")

    with pytest.raises(WorkspaceError):
        Workspace(root, max_read_bytes=5).read_text("large.txt")


def test_rejects_binary_file(workspace):
    (workspace.root / "binary.dat").write_bytes(b"\xff\xfe")

    with pytest.raises(WorkspaceError):
        workspace.read_text("binary.dat")


def test_missing_file_fails(workspace):
    with pytest.raises(WorkspaceError):
        workspace.read_text("missing.txt")


def test_workspace_root_must_exist(tmp_path):
    with pytest.raises(WorkspaceError):
        Workspace(tmp_path / "missing")


def test_read_limit_must_be_positive(tmp_path):
    with pytest.raises(ValueError):
        Workspace(tmp_path, max_read_bytes=0)


def test_delete_file(workspace):
    (workspace.root / "remove.txt").write_text("remove")

    assert "Deleted" in workspace.delete_file("remove.txt")
    assert not (workspace.root / "remove.txt").exists()


def test_delete_rejects_missing_file(workspace):
    with pytest.raises(WorkspaceError):
        workspace.delete_file("missing.txt")


def test_delete_rejects_directory(workspace):
    (workspace.root / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        workspace.delete_file("folder")


def test_move_file(workspace):
    (workspace.root / "old.txt").write_text("move me")

    result = workspace.move_file("old.txt", "folder/new.txt")

    assert "Moved" in result
    assert "sha256:" in result
    assert not (workspace.root / "old.txt").exists()
    assert workspace.read_text("folder/new.txt") == "move me"


def test_move_rejects_existing_destination(workspace):
    (workspace.root / "old.txt").write_text("old")
    (workspace.root / "new.txt").write_text("new")

    with pytest.raises(WorkspaceError):
        workspace.move_file("old.txt", "new.txt")

    assert workspace.read_text("old.txt") == "old"
    assert workspace.read_text("new.txt") == "new"


def test_move_rejects_missing_source(workspace):
    with pytest.raises(WorkspaceError):
        workspace.move_file("missing.txt", "new.txt")


def test_move_rejects_same_path(workspace):
    (workspace.root / "same.txt").write_text("content")

    with pytest.raises(WorkspaceError):
        workspace.move_file("same.txt", "same.txt")


def test_copy_file_preserves_source(workspace):
    (workspace.root / "original.txt").write_text("copy me")

    result = workspace.copy_file("original.txt", "backup/copy.txt")

    assert "Copied" in result
    assert "sha256:" in result
    assert workspace.read_text("original.txt") == "copy me"
    assert workspace.read_text("backup/copy.txt") == "copy me"


def test_copy_rejects_existing_destination(workspace):
    (workspace.root / "source.txt").write_text("source")
    (workspace.root / "target.txt").write_text("target")

    with pytest.raises(WorkspaceError):
        workspace.copy_file("source.txt", "target.txt")

    assert workspace.read_text("source.txt") == "source"
    assert workspace.read_text("target.txt") == "target"


def test_copy_rejects_missing_source(workspace):
    with pytest.raises(WorkspaceError):
        workspace.copy_file("missing.txt", "copy.txt")


def test_copy_rejects_same_path(workspace):
    (workspace.root / "same.txt").write_text("content")

    with pytest.raises(WorkspaceError):
        workspace.copy_file("same.txt", "same.txt")


def test_copy_rejects_unsafe_destination(workspace):
    (workspace.root / "source.txt").write_text("content")

    with pytest.raises(WorkspaceError):
        workspace.copy_file("source.txt", "../outside.txt")


def test_tools_have_expected_action_kinds(workspace):
    tools = {tool.name: tool for tool in create_workspace_tools(workspace)}

    assert len(tools) == 6
    assert tools["read_workspace_file"].kind is ActionKind.READ_FILE
    assert tools["write_workspace_file"].kind is ActionKind.WRITE_FILE
    assert tools["list_workspace_directory"].kind is ActionKind.READ_FILE
    assert tools["delete_workspace_file"].kind is ActionKind.DELETE_FILE
    assert tools["copy_workspace_file"].kind is ActionKind.COPY_FILE
    assert tools["move_workspace_file"].kind is ActionKind.MOVE_FILE


def test_register_workspace_tools(workspace):
    registry = ToolRegistry()

    registered = register_workspace_tools(registry, workspace)

    assert len(registered) == 6
    assert len(registry) == 6


def test_registration_conflict_does_not_partially_register(workspace):
    registry = ToolRegistry()
    registry.register(create_workspace_tools(workspace)[0])

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_tools(registry, workspace)

    assert registry.names() == ("read_workspace_file",)


def test_create_directory(workspace):
    result = workspace.create_directory("projects/demo")

    assert "Created directory" in result
    assert (workspace.root / "projects" / "demo").is_dir()


def test_create_directory_rejects_existing_directory(workspace):
    (workspace.root / "existing").mkdir()

    with pytest.raises(WorkspaceError):
        workspace.create_directory("existing")


def test_create_directory_rejects_existing_file(workspace):
    (workspace.root / "existing.txt").write_text("hello")

    with pytest.raises(WorkspaceError):
        workspace.create_directory("existing.txt")


def test_create_directory_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        workspace.create_directory("../outside")


def test_directory_tool_uses_write_permission(workspace):
    tools = {
        tool.name: tool
        for tool in create_workspace_tools(workspace)
    }

    assert (
        tools["create_workspace_directory"].kind
        is ActionKind.WRITE_FILE
    )

