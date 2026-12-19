"""Read-only metadata inspection for a WelvoxDive workspace."""

from __future__ import annotations

from datetime import datetime, timezone

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


def inspect_workspace_path(
    workspace: Workspace,
    relative_path: str,
) -> str:
    """Return safe metadata about one workspace file or directory."""

    if relative_path == ".":
        path = workspace.root
    else:
        path = workspace.resolve(relative_path)

    if not path.exists():
        raise WorkspaceError("Path does not exist.")

    if path.is_symlink():
        raise WorkspaceError("Symbolic links are not allowed.")

    if path.is_file():
        stat = path.stat()
        modified = datetime.fromtimestamp(
            stat.st_mtime,
            tz=timezone.utc,
        ).isoformat()

        return "\n".join([
            f"path: {relative_path}",
            "type: file",
            f"size_bytes: {stat.st_size}",
            f"extension: {path.suffix or '(none)'}",
            f"modified_utc: {modified}",
        ])

    if path.is_dir():
        entries = list(path.iterdir())
        files = 0
        directories = 0
        symlinks = 0
        other = 0

        for item in entries:
            if item.is_symlink():
                symlinks += 1
            elif item.is_file():
                files += 1
            elif item.is_dir():
                directories += 1
            else:
                other += 1

        return "\n".join([
            f"path: {relative_path}",
            "type: directory",
            f"files: {files}",
            f"directories: {directories}",
            f"symlinks: {symlinks}",
            f"other_entries: {other}",
            f"total_entries: {len(entries)}",
        ])

    raise WorkspaceError("Unsupported filesystem object.")


def create_workspace_inspection_tool(workspace: Workspace) -> Tool:
    """Create a read-only metadata inspection tool."""

    return Tool(
        name="inspect_workspace_path",
        description=(
            "Inspect metadata for a workspace file or directory. "
            "Returns file size, extension and modification time, "
            "or direct child counts for a directory. Does not read file content."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: inspect_workspace_path(
            workspace,
            params.get("path", ""),
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Workspace-relative path, or . for the root.",
                },
            },
            "required": ["path"],
        },
    )


def register_workspace_inspection_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register metadata inspection without overwriting an existing tool."""

    tool = create_workspace_inspection_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
