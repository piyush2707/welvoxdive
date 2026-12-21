
"""Read-only planning and validation for batches of workspace changes."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


MAX_PLANNED_CHANGES = 50
MAX_WRITE_CONTENT_BYTES = 1_000_000

_SUPPORTED_OPERATIONS = {
    "write",
    "delete",
    "copy",
    "move",
    "create_directory",
}


def _required_path(
    workspace: Workspace,
    value: Any,
    field_name: str,
) -> tuple[str, Path]:
    if not isinstance(value, str) or not value.strip():
        raise WorkspaceError(f"{field_name} must be a non-empty path.")

    path = workspace.resolve(value)
    normalized = path.relative_to(workspace.root).as_posix()
    return normalized, path


def plan_workspace_changes(
    workspace: Workspace,
    changes: list[dict[str, Any]],
) -> str:
    """Validate proposed changes and return a preview without modifying files."""

    if not isinstance(workspace, Workspace):
        raise TypeError("workspace must be a Workspace.")

    if not isinstance(changes, list) or not changes:
        raise WorkspaceError("A non-empty list of changes is required.")

    if len(changes) > MAX_PLANNED_CHANGES:
        raise WorkspaceError(
            f"A plan may contain at most {MAX_PLANNED_CHANGES} changes."
        )

    planned: list[str] = []
    claimed_targets: set[str] = set()
    read_sources: set[str] = set()
    counts = {name: 0 for name in _SUPPORTED_OPERATIONS}

    for index, change in enumerate(changes, start=1):
        if not isinstance(change, Mapping):
            raise WorkspaceError(f"Change {index} must be an object.")

        operation = change.get("op")

        if not isinstance(operation, str) or operation not in _SUPPORTED_OPERATIONS:
            raise WorkspaceError(
                f"Change {index} has an unsupported operation."
            )

        sources: list[str] = []

        if operation == "write":
            relative, path = _required_path(
                workspace, change.get("path"), f"Change {index} path"
            )
            content = change.get("content")

            if not isinstance(content, str):
                raise WorkspaceError(
                    f"Change {index} write content must be text."
                )

            content_bytes = len(content.encode("utf-8"))

            if content_bytes > MAX_WRITE_CONTENT_BYTES:
                raise WorkspaceError(
                    f"Change {index} content exceeds the write preview limit."
                )

            if path.exists() and not path.is_file():
                raise WorkspaceError(
                    f"Change {index} write target is not a regular file."
                )

            status = "replace" if path.exists() else "create"
            description = (
                f"{index}. WRITE ({status}): {relative} "
                f"({content_bytes} bytes)"
            )
            targets = [relative]

        elif operation == "delete":
            relative, path = _required_path(
                workspace, change.get("path"), f"Change {index} path"
            )

            if not path.exists() or not path.is_file():
                raise WorkspaceError(
                    f"Change {index} delete target must be an existing file."
                )

            description = f"{index}. DELETE: {relative}"
            targets = [relative]

        elif operation in {"copy", "move"}:
            source, source_path = _required_path(
                workspace, change.get("source"), f"Change {index} source"
            )
            destination, destination_path = _required_path(
                workspace,
                change.get("destination"),
                f"Change {index} destination",
            )

            if source_path == destination_path:
                raise WorkspaceError(
                    f"Change {index} source and destination are identical."
                )

            if not source_path.exists() or not source_path.is_file():
                raise WorkspaceError(
                    f"Change {index} source must be an existing regular file."
                )

            if destination_path.exists():
                raise WorkspaceError(
                    f"Change {index} destination already exists."
                )

            description = (
                f"{index}. {operation.upper()}: "
                f"{source} -> {destination}"
            )
            sources = [source]
            targets = [destination]

        else:
            relative, path = _required_path(
                workspace, change.get("path"), f"Change {index} path"
            )

            if path.exists():
                raise WorkspaceError(
                    f"Change {index} directory path already exists."
                )

            description = f"{index}. CREATE DIRECTORY: {relative}"
            targets = [relative]

        target_conflicts = (
            set(targets) & (claimed_targets | read_sources)
        )
        source_conflicts = set(sources) & claimed_targets
        conflicts = sorted(target_conflicts | source_conflicts)

        if conflicts:
            raise WorkspaceError(
                "Conflicting changes target the same path: "
                + ", ".join(conflicts)
            )

        claimed_targets.update(targets)
        read_sources.update(sources)
        counts[operation] += 1
        planned.append(description)

    summary = [
        "WORKSPACE CHANGE PLAN",
        f"Changes validated: {len(planned)}",
        "Status: valid preview; no files were changed.",
        "",
        *planned,
        "",
        "SUMMARY",
        f"Writes: {counts['write']}",
        f"Deletes: {counts['delete']}",
        f"Copies: {counts['copy']}",
        f"Moves: {counts['move']}",
        f"Directories: {counts['create_directory']}",
        "",
        "Note: Each operation is checked against the current workspace. "
        "This preview does not simulate the effects of earlier planned "
        "operations.",
    ]

    return "\n".join(summary)


def create_workspace_change_plan_tool(workspace: Workspace) -> Tool:
    """Create a read-only tool for previewing workspace changes."""

    return Tool(
        name="plan_workspace_changes",
        description=(
            "Validate and preview a batch of proposed workspace file changes. "
            "Supports write, delete, copy, move, and create_directory. "
            "This tool is read-only and never changes files."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: plan_workspace_changes(
            workspace,
            params.get("changes", []),
        ),
        parameters={
            "type": "object",
            "properties": {
                "changes": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": MAX_PLANNED_CHANGES,
                    "items": {
                        "type": "object",
                        "properties": {
                            "op": {
                                "type": "string",
                                "enum": sorted(_SUPPORTED_OPERATIONS),
                            },
                            "path": {"type": "string"},
                            "source": {"type": "string"},
                            "destination": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        "required": ["op"],
                    },
                }
            },
            "required": ["changes"],
        },
    )


def register_workspace_change_plan_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the planner without replacing an existing tool."""

    tool = create_workspace_change_plan_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
