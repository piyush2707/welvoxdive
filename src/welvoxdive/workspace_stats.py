
"""Bounded, read-only workspace statistics for WelvoxDive."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


DEFAULT_MAX_DEPTH = 6
MAX_DEPTH = 12
DEFAULT_MAX_ENTRIES = 500
MAX_ENTRIES = 1000


def get_workspace_stats(
    workspace: Workspace,
    relative_path: str = ".",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> str:
    """Summarize file counts, directory counts, sizes and extensions."""

    if (
        not isinstance(max_depth, int)
        or isinstance(max_depth, bool)
        or not 1 <= max_depth <= MAX_DEPTH
    ):
        raise WorkspaceError(
            f"max_depth must be between 1 and {MAX_DEPTH}."
        )

    if (
        not isinstance(max_entries, int)
        or isinstance(max_entries, bool)
        or not 1 <= max_entries <= MAX_ENTRIES
    ):
        raise WorkspaceError(
            f"max_entries must be between 1 and {MAX_ENTRIES}."
        )

    if relative_path == ".":
        root = workspace.root
    else:
        root = workspace.resolve(relative_path)

    if not root.exists() or not root.is_dir():
        raise WorkspaceError("Statistics target must be a directory.")

    file_count = 0
    directory_count = 0
    symlink_count = 0
    other_count = 0
    total_bytes = 0
    extensions: Counter[str] = Counter()
    entries_seen = 0
    truncated = False

    def walk(directory: Path, depth: int) -> None:
        nonlocal file_count
        nonlocal directory_count
        nonlocal symlink_count
        nonlocal other_count
        nonlocal total_bytes
        nonlocal entries_seen
        nonlocal truncated

        if truncated:
            return

        try:
            entries = sorted(
                directory.iterdir(),
                key=lambda item: item.name.casefold(),
            )
        except OSError as exc:
            raise WorkspaceError(
                "Could not read a workspace directory."
            ) from exc

        for item in entries:
            if entries_seen >= max_entries:
                truncated = True
                return

            entries_seen += 1

            if item.is_symlink():
                symlink_count += 1
                continue

            if item.is_file():
                try:
                    size = item.stat().st_size
                except OSError as exc:
                    raise WorkspaceError(
                        "Could not inspect a workspace file."
                    ) from exc

                file_count += 1
                total_bytes += size
                extensions[item.suffix.lower() or "(no extension)"] += 1
                continue

            if item.is_dir():
                directory_count += 1

                if depth < max_depth:
                    walk(item, depth + 1)

                if truncated:
                    return
                continue

            other_count += 1

    walk(root, 1)

    output = [
        f"Workspace path: {relative_path}",
        f"Files: {file_count}",
        f"Directories: {directory_count}",
        f"Symbolic links: {symlink_count}",
        f"Other entries: {other_count}",
        f"Total entries scanned: {entries_seen}",
        f"Total file size: {total_bytes} bytes",
        f"Total file size: {total_bytes / 1024:.2f} KB",
        "",
        "File types:",
    ]

    if extensions:
        for extension, count in sorted(
            extensions.items(),
            key=lambda item: (-item[1], item[0]),
        ):
            output.append(f"{extension}: {count}")
    else:
        output.append("(no files found)")

    if truncated:
        output.extend([
            "",
            f"Scan truncated at the {max_entries}-entry limit.",
        ])

    return "\n".join(output)


def create_workspace_stats_tool(workspace: Workspace) -> Tool:
    """Create a read-only workspace statistics tool."""

    return Tool(
        name="get_workspace_stats",
        description=(
            "Summarize workspace file counts, directory counts, total "
            "file size and file extension distribution. Uses bounded "
            "recursive traversal and never follows symbolic links. Read-only."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: get_workspace_stats(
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
                    "description": "Workspace-relative directory, or . for root.",
                },
                "max_depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_DEPTH,
                },
                "max_entries": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_ENTRIES,
                },
            },
        },
    )


def register_workspace_stats_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register statistics without replacing an existing tool."""

    tool = create_workspace_stats_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
