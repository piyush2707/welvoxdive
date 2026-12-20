
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_duplicates import (
    MAX_DEPTH,
    MAX_ENTRIES,
    MAX_FILE_BYTES,
    find_duplicate_workspace_files,
    create_workspace_duplicates_tool,
    register_workspace_duplicates_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_finds_identical_files(workspace):
    content = b"same file content"

    (workspace.root / "first.txt").write_bytes(content)
    (workspace.root / "second.txt").write_bytes(content)

    result = find_duplicate_workspace_files(workspace)

    assert "Duplicate groups: 1" in result
    assert "File: first.txt" in result
    assert "File: second.txt" in result
    assert "SHA-256:" in result


def test_different_files_are_not_duplicates(workspace):
    (workspace.root / "first.txt").write_text("alpha", encoding="utf-8")
    (workspace.root / "second.txt").write_text("bravo", encoding="utf-8")

    result = find_duplicate_workspace_files(workspace)

    assert "Duplicate groups: 0" in result


def test_same_size_but_different_content(workspace):
    (workspace.root / "first.txt").write_text("alpha", encoding="utf-8")
    (workspace.root / "second.txt").write_text("bravo", encoding="utf-8")

    result = find_duplicate_workspace_files(workspace)

    assert "Duplicate groups: 0" in result


def test_finds_binary_duplicates(workspace):
    content = b"\x00\x01\x02\xff"

    (workspace.root / "first.bin").write_bytes(content)
    (workspace.root / "second.bin").write_bytes(content)

    result = find_duplicate_workspace_files(workspace)

    assert "Duplicate groups: 1" in result


def test_finds_duplicates_in_nested_directories(workspace):
    first = workspace.root / "one"
    second = workspace.root / "two"

    first.mkdir()
    second.mkdir()

    (first / "file.txt").write_text("identical", encoding="utf-8")
    (second / "copy.txt").write_text("identical", encoding="utf-8")

    result = find_duplicate_workspace_files(workspace)

    assert "File: one/file.txt" in result
    assert "File: two/copy.txt" in result


def test_empty_files_can_be_duplicates(workspace):
    (workspace.root / "first.txt").write_bytes(b"")
    (workspace.root / "second.txt").write_bytes(b"")

    result = find_duplicate_workspace_files(workspace)

    assert "Duplicate groups: 1" in result


def test_files_with_unique_sizes_are_not_hashed(workspace):
    (workspace.root / "first.txt").write_bytes(b"a")
    (workspace.root / "second.txt").write_bytes(b"bb")

    result = find_duplicate_workspace_files(workspace)

    assert "Bytes hashed: 0" in result
    assert "Duplicate groups: 0" in result


def test_can_scan_subdirectory(workspace):
    folder = workspace.root / "nested"
    folder.mkdir()

    (folder / "first.txt").write_text("same", encoding="utf-8")
    (folder / "second.txt").write_text("same", encoding="utf-8")

    result = find_duplicate_workspace_files(workspace, "nested")

    assert "Workspace path: nested" in result
    assert "File: nested/first.txt" in result
    assert "File: nested/second.txt" in result


def test_depth_limit_is_respected(workspace):
    first = workspace.root / "first"
    second = first / "second"
    second.mkdir(parents=True)

    (first / "a.txt").write_text("same", encoding="utf-8")
    (second / "b.txt").write_text("same", encoding="utf-8")

    result = find_duplicate_workspace_files(
        workspace,
        max_depth=1,
    )

    assert "Duplicate groups: 0" in result


def test_entry_limit_truncates_scan(workspace):
    for index in range(10):
        (workspace.root / f"{index}.txt").write_text(
            "same",
            encoding="utf-8",
        )

    result = find_duplicate_workspace_files(
        workspace,
        max_entries=3,
    )

    assert "Entries scanned: 3" in result
    assert "Scan truncated" in result


def test_rejects_missing_directory(workspace):
    with pytest.raises(WorkspaceError):
        find_duplicate_workspace_files(workspace, "missing")


def test_rejects_file_as_scan_root(workspace):
    (workspace.root / "file.txt").write_text("data", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        find_duplicate_workspace_files(workspace, "file.txt")


def test_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        find_duplicate_workspace_files(workspace, "../outside")


@pytest.mark.parametrize(
    "value",
    [0, -1, MAX_DEPTH + 1, True, 1.5],
)
def test_rejects_invalid_depth(workspace, value):
    with pytest.raises(WorkspaceError):
        find_duplicate_workspace_files(
            workspace,
            max_depth=value,
        )


@pytest.mark.parametrize(
    "value",
    [0, -1, MAX_ENTRIES + 1, True, 1.5],
)
def test_rejects_invalid_entry_limit(workspace, value):
    with pytest.raises(WorkspaceError):
        find_duplicate_workspace_files(
            workspace,
            max_entries=value,
        )


def test_ignores_oversized_files(workspace):
    large = workspace.root / "large.bin"
    large.write_bytes(b"x" * (MAX_FILE_BYTES + 1))

    (workspace.root / "small.bin").write_bytes(b"small")

    result = find_duplicate_workspace_files(workspace)

    assert "Duplicate groups: 0" in result


def test_does_not_modify_files(workspace):
    first = workspace.root / "first.txt"
    second = workspace.root / "second.txt"

    first.write_text("same", encoding="utf-8")
    second.write_text("same", encoding="utf-8")

    before = (first.read_bytes(), second.read_bytes())

    find_duplicate_workspace_files(workspace)

    after = (first.read_bytes(), second.read_bytes())

    assert before == after


def test_duplicate_tool_is_read_only(workspace):
    tool = create_workspace_duplicates_tool(workspace)

    assert tool.name == "find_duplicate_workspace_files"
    assert tool.kind is ActionKind.READ_FILE


def test_duplicate_tool_runs(workspace):
    (workspace.root / "first.txt").write_text("same", encoding="utf-8")
    (workspace.root / "second.txt").write_text("same", encoding="utf-8")

    tool = create_workspace_duplicates_tool(workspace)
    result = tool.run({"path": "."})

    assert "Duplicate groups: 1" in result


def test_register_duplicate_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_duplicates_tool(registry, workspace)

    assert tool.name == "find_duplicate_workspace_files"
    assert "find_duplicate_workspace_files" in registry
    assert len(registry) == 1


def test_register_duplicate_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_duplicates_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_duplicates_tool(registry, workspace)

    assert len(registry) == 1
