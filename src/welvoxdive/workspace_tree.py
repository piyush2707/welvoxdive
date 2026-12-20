"""Bounded, read-only directory tree inspection for WelvoxDive."""

from __future__ import annotations

from pathlib import Path

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


DEFAULT_MAX_DEPTH = 4
DEFAULT_MAX_ENTRIES = 200
ABSOLUTE_MAX_DEPTH = 12
ABSOLUTE_MAX_ENTRIES = 1000


def get_workspace_tree(
    workspace: Workspace,
    relative_path: str = ".",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> str:
    """Return a bounded tree of workspace files and directories.

    Symbolic links are displayed but never followed.
    Depth and entry limits prevent unexpectedly large output.
    """

    if not isinstance(max_depth, int) or isinstance(max_depth, bool):
        raise WorkspaceError("max_depth must be an integer.")

    if not 1 <= max_depth <= ABSOLUTE_MAX_DEPTH:
        raise WorkspaceError(
            f"max_depth must be between 1 and {ABSOLUTE_MAX_DEPTH}."
        )

    if not isinstance(max_entries, int) or isinstance(max_entries, bool):
        raise WorkspaceError("max_entries must be an integer.")

    if not 1 <= max_entries <= ABSOLUTE_MAX_ENTRIES:
        raise WorkspaceError(
            f"max_entries must be between 1 and {ABSOLUTE_MAX_ENTRIES}."
        )

    if relative_path == ".":
        root = workspace.root
        display_root = "."
    else:
        root = workspace.resolve(relative_path)
        display_root = relative_path

    if not root.exists() or not root.is_dir():
        raise WorkspaceError("Tree root must be an existing directory.")

    lines = [f"{display_root}/"]
    entry_count = 0
    truncated = False

    def walk(directory: Path, depth: int, prefix: str) -> None:
        nonlocal entry_count, truncated

        if truncated:
            return

        try:
            entries = sorted(
                directory.iterdir(),
                key=lambda item: item.name.casefold(),
            )
        except OSError as exc:
            lines.append(prefix + "[unable to read directory]")
            return

        for index, item in enumerate(entries):
            if entry_count >= max_entries:
                lines.append(prefix + "... entry limit reached ...")
                truncated = True
                return

            is_last = index == len(entries) - 1
            connector = "└── " if is_last else "├── "
            child_prefix = "    " if is_last else "│   "

            if item.is_symlink():
                label = item.name + " [symlink]"
            elif item.is_dir():
                label = item.name + "/"
            elif item.is_file():
                label = item.name
            else:
                label = item.name + " [other]"

            lines.append(prefix + connector + label)
            entry_count += 1

            if (
                item.is_dir()
                and not item.is_symlink()
                and depth < max_depth
                and not truncated
            ):
                walk(item, depth + 1, prefix + child_prefix)

            if truncated:
                return

    walk(root, 1, "")

    if entry_count == 0:
        lines.append("(empty directory)")

    if not truncated:
        lines.append(f"\nTotal entries shown: {entry_count}")

    return "\n".join(lines)


def create_workspace_tree_tool(workspace: Workspace) -> Tool:
    """Create a read-only workspace tree tool."""

    return Tool(
        name="get_workspace_tree",
        description=(
            "Show a bounded recursive tree of files and directories "
            "inside the workspace. Supports a relative starting path, "
            "maximum depth and maximum entry count. Symbolic links "
            "are shown but never followed. Read-only."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: get_workspace_tree(
            workspace,
            params.get("path", "."),
            params.get("max_depth", DEFAULT_MAX_DEPTH),
            params.get("max_entries", DEFAULT_MAX_ENTRIES),
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Starting directory; defaults to workspace root.",
                },
                "max_depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": ABSOLUTE_MAX_DEPTH,
                },
                "max_entries": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": ABSOLUTE_MAX_ENTRIES,
                },
            },
        },
    )


def register_workspace_tree_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the tree tool without overwriting an existing tool."""

    tool = create_workspace_tree_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
