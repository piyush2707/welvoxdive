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
    (workspace.root / "notes.txt").write_text("Hello WelvoxDive", encoding="utf-8")
    assert workspace.read_text("notes.txt") == "Hello WelvoxDive"


def test_write_file(workspace):
    message = workspace.write_text("notes.txt", "New content")
    assert "Wrote" in message
    assert (workspace.root / "notes.txt").read_text() == "New content"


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

    workspace = Workspace(root)

    with pytest.raises(WorkspaceError):
        workspace.read_text("link.txt")


def test_rejects_oversized_file(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "large.txt").write_text("123456")

    workspace = Workspace(root, max_read_bytes=5)

    with pytest.raises(WorkspaceError):
        workspace.read_text("large.txt")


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


def test_tools_have_expected_action_kinds(workspace):
    tools = create_workspace_tools(workspace)

    assert [tool.name for tool in tools] == [
        "read_workspace_file",
        "write_workspace_file",
        "list_workspace_directory",
    ]

    assert tools[0].kind is ActionKind.READ_FILE
    assert tools[1].kind is ActionKind.WRITE_FILE
    assert tools[2].kind is ActionKind.READ_FILE


def test_tools_use_workspace(workspace):
    tools = {tool.name: tool for tool in create_workspace_tools(workspace)}

    tools["write_workspace_file"].run({
        "path": "hello.txt",
        "content": "Hello",
    })

    assert tools["read_workspace_file"].run({"path": "hello.txt"}) == "Hello"


def test_register_workspace_tools(workspace):
    registry = ToolRegistry()

    registered = register_workspace_tools(registry, workspace)

    assert len(registered) == 3
    assert len(registry) == 3
    assert set(registry.names()) == {
        "read_workspace_file",
        "write_workspace_file",
        "list_workspace_directory",
    }


def test_registration_conflict_does_not_partially_register(workspace):
    registry = ToolRegistry()
    existing = create_workspace_tools(workspace)[0]
    registry.register(existing)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_tools(registry, workspace)

    assert registry.names() == ("read_workspace_file",)
