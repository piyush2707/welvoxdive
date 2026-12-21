
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_change_plan import (
    MAX_PLANNED_CHANGES,
    create_workspace_change_plan_tool,
    plan_workspace_changes,
    register_workspace_change_plan_tool,
)


def test_plan_previews_multiple_operations_without_mutating(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "source.txt").write_text("source data")
    (tmp_path / "remove.txt").write_text("remove me")

    result = plan_workspace_changes(
        workspace,
        [
            {"op": "write", "path": "new.txt", "content": "hello"},
            {"op": "delete", "path": "remove.txt"},
            {
                "op": "copy",
                "source": "source.txt",
                "destination": "copy.txt",
            },
            {
                "op": "move",
                "source": "source.txt",
                "destination": "moved.txt",
            },
            {"op": "create_directory", "path": "projects/demo"},
        ],
    )

    assert "Changes validated: 5" in result
    assert "Status: valid preview" in result
    assert "1. WRITE (create): new.txt (5 bytes)" in result
    assert "2. DELETE: remove.txt" in result
    assert "3. COPY: source.txt -> copy.txt" in result
    assert "4. MOVE: source.txt -> moved.txt" in result
    assert "5. CREATE DIRECTORY: projects/demo" in result

    assert not (tmp_path / "new.txt").exists()
    assert (tmp_path / "remove.txt").read_text() == "remove me"
    assert not (tmp_path / "copy.txt").exists()
    assert (tmp_path / "source.txt").read_text() == "source data"
    assert not (tmp_path / "moved.txt").exists()
    assert not (tmp_path / "projects").exists()


def test_existing_file_write_is_previewed_as_replacement(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("old")

    result = plan_workspace_changes(
        workspace,
        [{"op": "write", "path": "notes.txt", "content": "new"}],
    )

    assert "WRITE (replace): notes.txt (3 bytes)" in result
    assert (tmp_path / "notes.txt").read_text() == "old"


@pytest.mark.parametrize(
    "change",
    [
        {"op": "write", "path": "../outside.txt", "content": "x"},
        {"op": "delete", "path": "../outside.txt"},
        {
            "op": "copy",
            "source": "../outside.txt",
            "destination": "copy.txt",
        },
        {
            "op": "move",
            "source": "source.txt",
            "destination": "../outside.txt",
        },
        {"op": "create_directory", "path": "../outside"},
    ],
)
def test_plan_rejects_parent_traversal(tmp_path, change):
    workspace = Workspace(tmp_path)
    (tmp_path / "source.txt").write_text("source")

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(workspace, [change])


def test_plan_rejects_absolute_paths(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{
                "op": "write",
                "path": str(tmp_path / "outside.txt"),
                "content": "no",
            }],
        )


def test_plan_rejects_unknown_operation(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{"op": "execute", "path": "file.txt"}],
        )


def test_plan_rejects_empty_change_list(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(workspace, [])


def test_plan_rejects_too_many_changes(tmp_path):
    workspace = Workspace(tmp_path)

    changes = [
        {
            "op": "write",
            "path": f"file-{index}.txt",
            "content": "data",
        }
        for index in range(MAX_PLANNED_CHANGES + 1)
    ]

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(workspace, changes)


def test_plan_rejects_missing_delete_target(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{"op": "delete", "path": "missing.txt"}],
        )


def test_plan_rejects_missing_copy_source(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{
                "op": "copy",
                "source": "missing.txt",
                "destination": "copy.txt",
            }],
        )


def test_plan_rejects_existing_copy_destination(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "source.txt").write_text("source")
    (tmp_path / "target.txt").write_text("existing")

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{
                "op": "copy",
                "source": "source.txt",
                "destination": "target.txt",
            }],
        )


def test_plan_rejects_identical_move_paths(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "source.txt").write_text("source")

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{
                "op": "move",
                "source": "source.txt",
                "destination": "source.txt",
            }],
        )


def test_plan_rejects_duplicate_target_paths(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError, match="Conflicting changes"):
        plan_workspace_changes(
            workspace,
            [
                {"op": "write", "path": "same.txt", "content": "one"},
                {"op": "write", "path": "same.txt", "content": "two"},
            ],
        )


def test_plan_rejects_non_text_write_content(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{"op": "write", "path": "file.txt", "content": 123}],
        )


def test_plan_rejects_write_target_that_is_directory(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{"op": "write", "path": "folder", "content": "data"}],
        )


def test_plan_rejects_existing_directory_creation_target(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "folder").mkdir()

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{"op": "create_directory", "path": "folder"}],
        )


def test_plan_rejects_symlink_path(tmp_path):
    workspace = Workspace(tmp_path)
    outside = tmp_path.parent / "outside-plan-target.txt"
    outside.write_text("protected")

    try:
        (tmp_path / "linked.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are not supported in this environment.")

    with pytest.raises(WorkspaceError):
        plan_workspace_changes(
            workspace,
            [{"op": "write", "path": "linked.txt", "content": "unsafe"}],
        )


def test_plan_counts_operations(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "source.txt").write_text("source")
    (tmp_path / "delete.txt").write_text("delete")

    result = plan_workspace_changes(
        workspace,
        [
            {"op": "write", "path": "new.txt", "content": "x"},
            {"op": "delete", "path": "delete.txt"},
            {
                "op": "copy",
                "source": "source.txt",
                "destination": "copy.txt",
            },
            {
                "op": "move",
                "source": "source.txt",
                "destination": "move.txt",
            },
            {"op": "create_directory", "path": "new-folder"},
        ],
    )

    assert "Writes: 1" in result
    assert "Deletes: 1" in result
    assert "Copies: 1" in result
    assert "Moves: 1" in result
    assert "Directories: 1" in result


def test_planner_tool_is_read_only(tmp_path):
    workspace = Workspace(tmp_path)
    tool = create_workspace_change_plan_tool(workspace)

    assert tool.name == "plan_workspace_changes"
    assert tool.kind is ActionKind.READ_FILE
    assert tool.output_is_untrusted is True

    result = tool.run({
        "changes": [
            {"op": "write", "path": "preview.txt", "content": "preview"}
        ]
    })

    assert "Status: valid preview" in result
    assert not (tmp_path / "preview.txt").exists()


def test_register_planner_tool(tmp_path):
    workspace = Workspace(tmp_path)
    registry = ToolRegistry()

    registered = register_workspace_change_plan_tool(registry, workspace)

    assert registered.name == "plan_workspace_changes"
    assert "plan_workspace_changes" in registry.names()


def test_register_planner_rejects_duplicate_name(tmp_path):
    workspace = Workspace(tmp_path)
    registry = ToolRegistry()

    register_workspace_change_plan_tool(registry, workspace)

    with pytest.raises(ValueError, match="name conflict"):
        register_workspace_change_plan_tool(registry, workspace)
