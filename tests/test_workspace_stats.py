
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_stats import (
    MAX_DEPTH,
    MAX_ENTRIES,
    get_workspace_stats,
    create_workspace_stats_tool,
    register_workspace_stats_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_counts_files_directories_and_sizes(workspace):
    root = workspace.root

    (root / "first.txt").write_text("hello", encoding="utf-8")
    (root / "second.py").write_text("12345", encoding="utf-8")
    (root / "folder").mkdir()
    (root / "folder" / "third.txt").write_text(
        "world!",
        encoding="utf-8",
    )

    result = get_workspace_stats(workspace)

    assert "Files: 3" in result
    assert "Directories: 1" in result
    assert "Total file size: 16 bytes" in result
    assert ".txt: 2" in result
    assert ".py: 1" in result


def test_counts_files_without_extensions(workspace):
    (workspace.root / "LICENSE").write_text("MIT", encoding="utf-8")

    result = get_workspace_stats(workspace)

    assert "(no extension): 1" in result


def test_empty_workspace(workspace):
    result = get_workspace_stats(workspace)

    assert "Files: 0" in result
    assert "Directories: 0" in result
    assert "Total file size: 0 bytes" in result
    assert "(no files found)" in result


def test_extensions_are_case_insensitive(workspace):
    (workspace.root / "first.TXT").write_text("a", encoding="utf-8")
    (workspace.root / "second.txt").write_text("b", encoding="utf-8")

    result = get_workspace_stats(workspace)

    assert ".txt: 2" in result


def test_can_scan_subdirectory(workspace):
    folder = workspace.root / "nested"
    folder.mkdir()
    (folder / "file.txt").write_text("data", encoding="utf-8")

    result = get_workspace_stats(workspace, "nested")

    assert "Workspace path: nested" in result
    assert "Files: 1" in result
    assert "Total file size: 4 bytes" in result


def test_depth_one_counts_only_root_entries(workspace):
    root = workspace.root

    (root / "root.txt").write_text("root", encoding="utf-8")
    folder = root / "nested"
    folder.mkdir()
    (folder / "inside.txt").write_text("inside", encoding="utf-8")

    result = get_workspace_stats(
        workspace,
        max_depth=1,
    )

    assert "Files: 1" in result
    assert "Directories: 1" in result
    assert ".txt: 1" in result
    assert "Total file size: 4 bytes" in result


def test_depth_two_counts_one_nested_level(workspace):
    first = workspace.root / "first"
    second = first / "second"
    second.mkdir(parents=True)

    (workspace.root / "root.txt").write_text("root", encoding="utf-8")
    (first / "visible.txt").write_text("visible", encoding="utf-8")
    (second / "hidden.txt").write_text("hidden", encoding="utf-8")

    result = get_workspace_stats(
        workspace,
        max_depth=2,
    )

    assert "Files: 2" in result
    assert ".txt: 2" in result
    assert "Total file size: 11 bytes" in result


def test_entry_limit_truncates_scan(workspace):
    for index in range(10):
        (workspace.root / f"{index}.txt").write_text(
            "x",
            encoding="utf-8",
        )

    result = get_workspace_stats(
        workspace,
        max_entries=3,
    )

    assert "Total entries scanned: 3" in result
    assert "Scan truncated at the 3-entry limit." in result


def test_counts_symbolic_links_without_following_them(
    workspace,
    tmp_path_factory,
):
    outside = tmp_path_factory.mktemp("outside-directory")
    (outside / "secret.txt").write_text(
        "secret",
        encoding="utf-8",
    )

    link = workspace.root / "linked-folder"

    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are unavailable.")

    result = get_workspace_stats(workspace)

    assert "Symbolic links: 1" in result
    assert "Files: 0" in result
    assert "Directories: 0" in result
    assert "secret.txt" not in result


def test_counts_file_symlinks_without_following_them(
    workspace,
    tmp_path_factory,
):
    outside = tmp_path_factory.mktemp("outside-file")
    target = outside / "secret.txt"
    target.write_text("secret", encoding="utf-8")

    link = workspace.root / "linked.txt"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are unavailable.")

    result = get_workspace_stats(workspace)

    assert "Symbolic links: 1" in result
    assert "Files: 0" in result
    assert "Total file size: 0 bytes" in result


def test_rejects_missing_directory(workspace):
    with pytest.raises(WorkspaceError):
        get_workspace_stats(workspace, "missing")


def test_rejects_file_as_root(workspace):
    (workspace.root / "file.txt").write_text("data", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        get_workspace_stats(workspace, "file.txt")


def test_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        get_workspace_stats(workspace, "../outside")


def test_rejects_symbolic_link_as_scan_root(
    workspace,
    tmp_path_factory,
):
    outside = tmp_path_factory.mktemp("outside-root")

    link = workspace.root / "linked"

    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are unavailable.")

    with pytest.raises(WorkspaceError):
        get_workspace_stats(workspace, "linked")


@pytest.mark.parametrize(
    "value",
    [0, -1, MAX_DEPTH + 1, True, 1.5],
)
def test_rejects_invalid_depth(workspace, value):
    with pytest.raises(WorkspaceError):
        get_workspace_stats(workspace, max_depth=value)


@pytest.mark.parametrize(
    "value",
    [0, -1, MAX_ENTRIES + 1, True, 1.5],
)
def test_rejects_invalid_entry_limit(workspace, value):
    with pytest.raises(WorkspaceError):
        get_workspace_stats(workspace, max_entries=value)


def test_does_not_modify_workspace(workspace):
    file_path = workspace.root / "file.txt"
    file_path.write_text("original", encoding="utf-8")

    before = file_path.read_bytes()
    get_workspace_stats(workspace)
    after = file_path.read_bytes()

    assert before == after


def test_stats_tool_is_read_only(workspace):
    tool = create_workspace_stats_tool(workspace)

    assert tool.name == "get_workspace_stats"
    assert tool.kind is ActionKind.READ_FILE


def test_stats_tool_runs(workspace):
    (workspace.root / "file.txt").write_text("hello", encoding="utf-8")

    tool = create_workspace_stats_tool(workspace)
    result = tool.run({"path": "."})

    assert "Files: 1" in result
    assert ".txt: 1" in result
    assert "Total file size: 5 bytes" in result


def test_register_stats_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_stats_tool(registry, workspace)

    assert tool.name == "get_workspace_stats"
    assert "get_workspace_stats" in registry
    assert len(registry) == 1


def test_register_stats_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_stats_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_stats_tool(registry, workspace)

    assert len(registry) == 1
