
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_batch_read import (
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_TOTAL_BYTES,
    MAX_FILE_BYTES,
    MAX_PATHS,
    MAX_TOTAL_BYTES,
    create_workspace_batch_read_tool,
    read_workspace_files,
    register_workspace_batch_read_tool,
)


@pytest.fixture
def workspace(tmp_path):
    return Workspace(tmp_path)


def test_reads_multiple_files(workspace):
    (workspace.root / "first.txt").write_text(
        "First file",
        encoding="utf-8",
    )
    (workspace.root / "second.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["first.txt", "second.py"],
    )

    assert "File: first.txt" in result
    assert "First file" in result
    assert "File: second.py" in result
    assert "print('hello')" in result
    assert "Total bytes returned: 24" in result


def test_reads_file_inside_subdirectory(workspace):
    folder = workspace.root / "src"
    folder.mkdir()
    (folder / "main.py").write_text(
        "print('WelvoxDive')",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["src/main.py"],
    )

    assert "File: src/main.py" in result
    assert "print('WelvoxDive')" in result


def test_reports_empty_file(workspace):
    (workspace.root / "empty.txt").write_text(
        "",
        encoding="utf-8",
    )

    result = read_workspace_files(workspace, ["empty.txt"])

    assert "File: empty.txt" in result
    assert "Bytes returned: 0" in result


def test_respects_per_file_byte_limit(workspace):
    (workspace.root / "large.txt").write_text(
        "abcdefghij",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["large.txt"],
        max_file_bytes=4,
    )

    assert "abcd" in result
    assert "efghij" not in result
    assert "Bytes returned: 4" in result
    assert "[File truncated at the 4-byte limit.]" in result


def test_respects_total_byte_limit(workspace):
    (workspace.root / "first.txt").write_text(
        "1234",
        encoding="utf-8",
    )
    (workspace.root / "second.txt").write_text(
        "beta",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["first.txt", "second.txt"],
        max_file_bytes=10,
        max_total_bytes=5,
    )

    assert "1234" in result
    assert "File: second.txt" in result
    assert "Bytes returned: 1" in result
    assert "Total bytes returned: 5" in result
    assert "[File truncated at the 1-byte limit.]" in result


def test_skips_later_files_when_total_limit_is_reached(workspace):
    (workspace.root / "first.txt").write_text(
        "1234",
        encoding="utf-8",
    )
    (workspace.root / "second.txt").write_text(
        "second",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["first.txt", "second.txt"],
        max_total_bytes=4,
    )

    assert "1234" in result
    assert "[Skipped: total byte limit reached.]" in result


def test_respects_workspace_read_limit(tmp_path):
    workspace = Workspace(tmp_path, max_read_bytes=4)

    (tmp_path / "large.txt").write_text(
        "abcdefgh",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["large.txt"],
        max_file_bytes=20,
    )

    assert "abcd" in result
    assert "Bytes returned: 4" in result
    assert "[File truncated at the 4-byte limit.]" in result


def test_handles_utf8_character_split_at_byte_limit(workspace):
    (workspace.root / "unicode.txt").write_text(
        "A€B",
        encoding="utf-8",
    )

    result = read_workspace_files(
        workspace,
        ["unicode.txt"],
        max_file_bytes=2,
    )

    assert "A" in result
    assert "€" not in result
    assert "Bytes returned: 1" in result
    assert "[File truncated at the 2-byte limit.]" in result


def test_reads_valid_multibyte_utf8(workspace):
    (workspace.root / "unicode.txt").write_text(
        "Hello €",
        encoding="utf-8",
    )

    result = read_workspace_files(workspace, ["unicode.txt"])

    assert "Hello €" in result


def test_rejects_invalid_utf8(workspace):
    (workspace.root / "binary.dat").write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(WorkspaceError, match="UTF-8"):
        read_workspace_files(workspace, ["binary.dat"])


def test_rejects_missing_file(workspace):
    with pytest.raises(WorkspaceError, match="does not exist"):
        read_workspace_files(workspace, ["missing.txt"])


def test_rejects_directory(workspace):
    (workspace.root / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, ["folder"])


def test_rejects_unsafe_path(workspace):
    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, ["../outside.txt"])


def test_rejects_absolute_path(workspace, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, [str(outside)])


def test_rejects_symlink_file(workspace, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    try:
        (workspace.root / "linked.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are unavailable.")

    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, ["linked.txt"])


def test_rejects_empty_path_list(workspace):
    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, [])


def test_rejects_non_list_paths(workspace):
    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, "file.txt")


def test_rejects_empty_path_item(workspace):
    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, ["file.txt", " "])


def test_rejects_non_string_path_item(workspace):
    with pytest.raises(WorkspaceError):
        read_workspace_files(workspace, ["file.txt", 123])


def test_rejects_duplicate_paths(workspace):
    (workspace.root / "file.txt").write_text("hello", encoding="utf-8")

    with pytest.raises(WorkspaceError, match="Duplicate"):
        read_workspace_files(
            workspace,
            ["file.txt", "file.txt"],
        )


def test_rejects_too_many_paths(workspace):
    paths = [f"file-{index}.txt" for index in range(MAX_PATHS + 1)]

    with pytest.raises(WorkspaceError, match="maximum"):
        read_workspace_files(workspace, paths)


@pytest.mark.parametrize(
    "value",
    [0, -1, MAX_FILE_BYTES + 1, True, 1.5],
)
def test_rejects_invalid_per_file_limit(workspace, value):
    with pytest.raises(WorkspaceError):
        read_workspace_files(
            workspace,
            ["file.txt"],
            max_file_bytes=value,
        )


@pytest.mark.parametrize(
    "value",
    [0, -1, MAX_TOTAL_BYTES + 1, True, 1.5],
)
def test_rejects_invalid_total_limit(workspace, value):
    with pytest.raises(WorkspaceError):
        read_workspace_files(
            workspace,
            ["file.txt"],
            max_total_bytes=value,
        )


def test_default_limits_are_valid():
    assert 1 <= DEFAULT_MAX_FILE_BYTES <= MAX_FILE_BYTES
    assert 1 <= DEFAULT_MAX_TOTAL_BYTES <= MAX_TOTAL_BYTES


def test_batch_read_does_not_modify_workspace(workspace):
    file_path = workspace.root / "file.txt"
    file_path.write_text("original", encoding="utf-8")

    before = file_path.read_bytes()

    read_workspace_files(workspace, ["file.txt"])

    after = file_path.read_bytes()

    assert before == after


def test_batch_read_tool_is_read_only(workspace):
    tool = create_workspace_batch_read_tool(workspace)

    assert tool.name == "read_workspace_files"
    assert tool.kind is ActionKind.READ_FILE


def test_batch_read_tool_runs(workspace):
    (workspace.root / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    tool = create_workspace_batch_read_tool(workspace)
    result = tool.run({"paths": ["main.py"]})

    assert "print('hello')" in result


def test_register_batch_read_tool(workspace):
    registry = ToolRegistry()

    tool = register_workspace_batch_read_tool(
        registry,
        workspace,
    )

    assert tool.name == "read_workspace_files"
    assert "read_workspace_files" in registry
    assert len(registry) == 1


def test_register_batch_read_tool_rejects_conflict(workspace):
    registry = ToolRegistry()

    register_workspace_batch_read_tool(registry, workspace)

    with pytest.raises(ValueError, match="conflict"):
        register_workspace_batch_read_tool(registry, workspace)

    assert len(registry) == 1
