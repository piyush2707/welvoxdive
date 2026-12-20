
"""Bounded, read-only text previews for a WelvoxDive workspace."""

from __future__ import annotations

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


MAX_PREVIEW_BYTES = 128_000
DEFAULT_MAX_LINES = 40
MAX_PREVIEW_LINES = 100


def preview_workspace_file(
    workspace: Workspace,
    relative_path: str,
    start_line: int = 1,
    max_lines: int = DEFAULT_MAX_LINES,
) -> str:
    """Preview a bounded range of lines from a UTF-8 workspace file."""

    if not isinstance(start_line, int) or isinstance(start_line, bool):
        raise WorkspaceError("start_line must be an integer.")

    if start_line < 1:
        raise WorkspaceError("start_line must be at least 1.")

    if not isinstance(max_lines, int) or isinstance(max_lines, bool):
        raise WorkspaceError("max_lines must be an integer.")

    if not 1 <= max_lines <= MAX_PREVIEW_LINES:
        raise WorkspaceError(
            f"max_lines must be between 1 and {MAX_PREVIEW_LINES}."
        )

    path = workspace.resolve(relative_path)

    if not path.exists() or not path.is_file():
        raise WorkspaceError(
            "Preview target must be an existing regular file."
        )

    byte_limit = min(workspace.max_read_bytes, MAX_PREVIEW_BYTES)

    try:
        with path.open("rb") as file_handle:
            raw = file_handle.read(byte_limit + 1)
    except OSError as exc:
        raise WorkspaceError(
            "Could not read the preview file."
        ) from exc

    was_truncated = len(raw) > byte_limit

    if was_truncated:
        raw = raw[:byte_limit]

    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        if was_truncated and exc.end == len(raw):
            try:
                content = raw[:exc.start].decode("utf-8")
            except UnicodeDecodeError:
                raise WorkspaceError(
                    "Preview target is not valid UTF-8 text."
                ) from None
        else:
            raise WorkspaceError(
                "Preview target is not valid UTF-8 text."
            ) from None

    lines = content.splitlines()
    first_index = start_line - 1
    selected = lines[first_index:first_index + max_lines]

    output = [
        f"File: {relative_path}",
        f"Requested start line: {start_line}",
        f"Lines returned: {len(selected)}",
    ]

    if selected:
        for number, line in enumerate(selected, start=start_line):
            output.append(f"{number:04d} | {line}")
    else:
        output.append("(no lines in the requested range)")

    if first_index + len(selected) < len(lines):
        output.append("(additional lines omitted by line limit)")

    if was_truncated:
        output.append("(file preview truncated by byte limit)")

    return "\n".join(output)


def create_workspace_preview_tool(workspace: Workspace) -> Tool:
    """Create a read-only file preview tool."""

    return Tool(
        name="preview_workspace_file",
        description=(
            "Preview a bounded range of lines from a UTF-8 text file "
            "inside the workspace. Output includes line numbers. "
            "The tool is read-only and enforces byte and line limits."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: preview_workspace_file(
            workspace,
            params.get("path", ""),
            params.get("start_line", 1),
            params.get("max_lines", DEFAULT_MAX_LINES),
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Workspace-relative file path.",
                },
                "start_line": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "One-based line number to start from.",
                },
                "max_lines": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_PREVIEW_LINES,
                },
            },
            "required": ["path"],
        },
    )


def register_workspace_preview_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the preview tool without replacing an existing tool."""

    tool = create_workspace_preview_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
