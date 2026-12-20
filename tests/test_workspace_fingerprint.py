
import hashlib

import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_fingerprint import (
    HASH_CHUNK_BYTES,
    MAX_HASH_BYTES,
    create_workspace_fingerprint_tool,
    fingerprint_workspace_file,
    register_workspace_fingerprint_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_fingerprint_returns_sha256(workspace):
    content = b"WelvoxDive fingerprint test"
    (workspace.root / "sample.txt").write_bytes(content)

    result = fingerprint_workspace_file(workspace, "sample.txt")
    expected = hashlib.sha256(content).hexdigest()

    assert f"SHA-256: {expected}" in result
    assert f"Size bytes: {len(content)}" in result
    assert "File: sample.txt" in result


def test_same_content_has_same_fingerprint(workspace):
    content = b"identical content"

    (workspace.root / "first.txt").write_bytes(content)
    (workspace.root / "second.txt").write_bytes(content)

    first = fingerprint_workspace_file(workspace, "first.txt")
    second = fingerprint_workspace_file(workspace, "second.txt")

    first_hash = first.split("SHA-256: ")[1]
    second_hash = second.split("SHA-256: ")[1]

    assert first_hash == second_hash


def test_different_content_has_different_fingerprint(workspace):
    (workspace.root / "first.txt").write_text("alpha", encoding="utf-8")
    (workspace.root / "second.txt").write_text("beta", encoding="utf-8")

    first = fingerprint_workspace_file(workspace, "first.txt")
    second = fingerprint_workspace_file(workspace, "second.txt")

    assert first.split("SHA-256: ")[1] != second.split("SHA-256: ")[1]


def test_fingerprint_handles_empty_file(workspace):
    (workspace.root / "empty.txt").write_bytes(b"")

    result = fingerprint_workspace_file(workspace, "empty.txt")
    expected = hashlib.sha256(b"").hexdigest()

    assert "Size bytes: 0" in result
    assert f"SHA-256: {expected}" in result


def test_fingerprint_handles_binary_file(workspace):
    content = bytes(range(256))
    (workspace.root / "binary.dat").write_bytes(content)

    result = fingerprint_workspace_file(workspace, "binary.dat")
    expected = hashlib.sha256(content).hexdigest()

    assert f"SHA-256: {expected}" in result


def test_fingerprint_reads_multiple_chunks(workspace):
    content = b"a" * (HASH_CHUNK_BYTES * 2 + 17)
    (workspace.root / "large.txt").write_bytes(content)

    result = fingerprint_workspace_file(workspace, "large.txt")
    expected = hashlib.sha256(content).hexdigest()

    assert f"Size bytes: {len(content)}" in result
    assert f"SHA-256: {expected}" in result


def test_fingerprint_rejects_missing_file(workspace):
    with pytest.raises(WorkspaceError):
        fingerprint_workspace_file(workspace, "missing.txt")


def test_fingerprint_rejects_directory(workspace):
    (workspace.root / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        fingerprint_workspace_file(workspace, "folder")


def test_fingerprint_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        fingerprint_workspace_file(workspace, "../outside.txt")


def test_fingerprint_rejects_oversized_file(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()

    workspace = Workspace(root)
    (root / "large.bin").write_bytes(b"x" * (MAX_HASH_BYTES + 1))

    with pytest.raises(WorkspaceError, match="fingerprint limit"):
        fingerprint_workspace_file(workspace, "large.bin")


def test_fingerprint_does_not_modify_file(workspace):
    content = b"keep this content unchanged"
    path = workspace.root / "sample.txt"
    path.write_bytes(content)

    fingerprint_workspace_file(workspace, "sample.txt")

    assert path.read_bytes() == content


def test_fingerprint_tool_is_read_only(workspace):
    tool = create_workspace_fingerprint_tool(workspace)

    assert tool.name == "fingerprint_workspace_file"
    assert tool.kind is ActionKind.READ_FILE


def test_fingerprint_tool_runs(workspace):
    (workspace.root / "sample.txt").write_text(
        "hello",
        encoding="utf-8",
    )

    tool = create_workspace_fingerprint_tool(workspace)
    result = tool.run({"path": "sample.txt"})

    assert "SHA-256:" in result
    assert "Size bytes: 5" in result


def test_register_fingerprint_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_fingerprint_tool(registry, workspace)

    assert tool.name == "fingerprint_workspace_file"
    assert "fingerprint_workspace_file" in registry
    assert len(registry) == 1


def test_register_fingerprint_tool_rejects_conflict(workspace):
    registry = ToolRegistry()
    register_workspace_fingerprint_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_fingerprint_tool(registry, workspace)

    assert len(registry) == 1
