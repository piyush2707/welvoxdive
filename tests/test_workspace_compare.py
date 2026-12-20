
import hashlib

import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_compare import (
    HASH_CHUNK_BYTES,
    MAX_COMPARE_BYTES,
    compare_workspace_files,
    create_workspace_compare_tool,
    register_workspace_compare_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_identical_files_are_detected(workspace):
    content = b"WelvoxDive comparison"

    (workspace.root / "first.txt").write_bytes(content)
    (workspace.root / "second.txt").write_bytes(content)

    result = compare_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "Identical content: yes" in result


def test_different_files_are_detected(workspace):
    (workspace.root / "first.txt").write_bytes(b"alpha")
    (workspace.root / "second.txt").write_bytes(b"beta")

    result = compare_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "Identical content: no" in result


def test_different_sizes_are_detected(workspace):
    (workspace.root / "first.txt").write_bytes(b"short")
    (workspace.root / "second.txt").write_bytes(b"much longer")

    result = compare_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "Identical content: no" in result
    assert "First size bytes: 5" in result


def test_empty_files_are_identical(workspace):
    (workspace.root / "first.txt").write_bytes(b"")
    (workspace.root / "second.txt").write_bytes(b"")

    result = compare_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert "Identical content: yes" in result


def test_binary_files_are_compared(workspace):
    content = bytes(range(256))

    (workspace.root / "first.bin").write_bytes(content)
    (workspace.root / "second.bin").write_bytes(content)

    result = compare_workspace_files(
        workspace,
        "first.bin",
        "second.bin",
    )

    assert "Identical content: yes" in result


def test_different_binary_files_are_detected(workspace):
    (workspace.root / "first.bin").write_bytes(b"\x00\x01\x02")
    (workspace.root / "second.bin").write_bytes(b"\x00\x01\x03")

    result = compare_workspace_files(
        workspace,
        "first.bin",
        "second.bin",
    )

    assert "Identical content: no" in result


def test_comparison_reports_sha256(workspace):
    content = b"hash verification"

    (workspace.root / "first.txt").write_bytes(content)
    (workspace.root / "second.txt").write_bytes(content)

    result = compare_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    expected = hashlib.sha256(content).hexdigest()

    assert result.count(expected) == 2


def test_comparison_handles_multiple_chunks(workspace):
    content = b"x" * (HASH_CHUNK_BYTES * 2 + 100)

    (workspace.root / "first.bin").write_bytes(content)
    (workspace.root / "second.bin").write_bytes(content)

    result = compare_workspace_files(
        workspace,
        "first.bin",
        "second.bin",
    )

    assert "Identical content: yes" in result


def test_comparison_rejects_missing_file(workspace):
    (workspace.root / "first.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        compare_workspace_files(
            workspace,
            "first.txt",
            "missing.txt",
        )


def test_comparison_rejects_directory(workspace):
    (workspace.root / "first.txt").write_text("hello", encoding="utf-8")
    (workspace.root / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        compare_workspace_files(
            workspace,
            "first.txt",
            "folder",
        )


def test_comparison_rejects_unsafe_path(workspace):
    (workspace.root / "first.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        compare_workspace_files(
            workspace,
            "first.txt",
            "../outside.txt",
        )


def test_comparison_rejects_oversized_file(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    workspace = Workspace(root)

    (root / "large.bin").write_bytes(
        b"x" * (MAX_COMPARE_BYTES + 1)
    )
    (root / "small.bin").write_bytes(b"small")

    with pytest.raises(WorkspaceError, match="size limit"):
        compare_workspace_files(
            workspace,
            "large.bin",
            "small.bin",
        )


def test_comparison_does_not_modify_files(workspace):
    first_content = b"first original"
    second_content = b"second original"

    first = workspace.root / "first.txt"
    second = workspace.root / "second.txt"

    first.write_bytes(first_content)
    second.write_bytes(second_content)

    compare_workspace_files(
        workspace,
        "first.txt",
        "second.txt",
    )

    assert first.read_bytes() == first_content
    assert second.read_bytes() == second_content


def test_comparison_tool_is_read_only(workspace):
    tool = create_workspace_compare_tool(workspace)

    assert tool.name == "compare_workspace_files"
    assert tool.kind is ActionKind.READ_FILE


def test_comparison_tool_runs(workspace):
    (workspace.root / "first.txt").write_text("same", encoding="utf-8")
    (workspace.root / "second.txt").write_text("same", encoding="utf-8")

    tool = create_workspace_compare_tool(workspace)

    result = tool.run({
        "first_path": "first.txt",
        "second_path": "second.txt",
    })

    assert "Identical content: yes" in result


def test_register_comparison_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_compare_tool(registry, workspace)

    assert tool.name == "compare_workspace_files"
    assert "compare_workspace_files" in registry
    assert len(registry) == 1


def test_register_comparison_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_compare_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_compare_tool(registry, workspace)

    assert len(registry) == 1
