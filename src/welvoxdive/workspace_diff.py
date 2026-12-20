
"""Bounded, read-only unified text diffs for a WelvoxDive workspace."""

from __future__ import annotations

import difflib

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


MAX_DIFF_FILE_BYTES = 128_000
DEFAULT_CONTEXT_LINES = 3
MAX_CONTEXT_LINES = 10
DEFAULT_MAX_OUTPUT_LINES = 200
MAX_OUTPUT_LINES = 300


def _read_text_file(workspace: Workspace, relative_path: str) -> list[str]:
    """Read a bounded UTF-8 text file as lines."""

    path = workspace.resolve(relative_path)

    if path.is_symlink():
        raise WorkspaceError("Symbolic links are not allowed.")

    if not path.exists() or not path.is_file():
        raise WorkspaceError(
            "Both diff targets must be existing regular files."
        )

    byte_limit = min(workspace.max_read_bytes, MAX_DIFF_FILE_BYTES)

    try:
        if path.stat().st_size > byte_limit:
            raise WorkspaceError("File exceeds the text diff size limit.")

        with path.open("rb") as file_handle:
            raw = file_handle.read(byte_limit + 1)

    except WorkspaceError:
        raise
    except OSError as exc:
        raise WorkspaceError("Could not read a diff file.") from exc

    if len(raw) > byte_limit:
        raise WorkspaceError("File exceeds the text diff size limit.")

    if b"\x00" in raw:
        raise WorkspaceError("Binary files cannot be text-diffed.")

    try:
        return raw.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError as exc:
        raise WorkspaceError(
            "Diff targets must contain valid UTF-8 text."
        ) from exc


def diff_workspace_files(
    workspace: Workspace,
    first_path: str,
    second_path: str,
    context_lines: int = DEFAULT_CONTEXT_LINES,
    max_output_lines: int = DEFAULT_MAX_OUTPUT_LINES,
) -> str:
    """Return a bounded unified diff between two workspace text files."""

    if (
        not isinstance(context_lines, int)
        or isinstance(context_lines, bool)
        or not 0 <= context_lines <= MAX_CONTEXT_LINES
    ):
        raise WorkspaceError(
            f"context_lines must be between 0 and {MAX_CONTEXT_LINES}."
        )

    if (
        not isinstance(max_output_lines, int)
        or isinstance(max_output_lines, bool)
        or not 1 <= max_output_lines <= MAX_OUTPUT_LINES
    ):
        raise WorkspaceError(
            f"max_output_lines must be between 1 and {MAX_OUTPUT_LINES}."
        )

    first_lines = _read_text_file(workspace, first_path)
    second_lines = _read_text_file(workspace, second_path)

    diff_lines = list(difflib.unified_diff(
        first_lines,
        second_lines,
        fromfile=first_path,
        tofile=second_path,
        n=context_lines,
        lineterm="",
    ))

    if not diff_lines:
        return "\n".join([
            f"First file: {first_path}",
            f"Second file: {second_path}",
            "Differences: none",
            "Files have identical text content.",
        ])

    selected = diff_lines[:max_output_lines]

    output = [
        f"First file: {first_path}",
        f"Second file: {second_path}",
        f"Diff lines returned: {len(selected)}",
        "",
        *selected,
    ]

    if len(diff_lines) > max_output_lines:
        output.append(
            f"(diff truncated; {len(diff_lines) - max_output_lines} "
            "additional lines omitted)"
        )

    return "\n".join(output)


def create_workspace_diff_tool(workspace: Workspace) -> Tool:
    """Create a read-only workspace text diff tool."""

    return Tool(
        name="diff_workspace_files",
        description=(
            "Show a unified text diff between two UTF-8 workspace files. "
            "Displays added and removed lines. Binary and oversized files "
            "are rejected. Output is bounded and read-only."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: diff_workspace_files(
            workspace,
            params.get("first_path", ""),
            params.get("second_path", ""),
            params.get("context_lines", DEFAULT_CONTEXT_LINES),
            params.get("max_output_lines", DEFAULT_MAX_OUTPUT_LINES),
        ),
        parameters={
            "type": "object",
            "properties": {
                "first_path": {
                    "type": "string",
                    "description": "Workspace-relative path of the original file.",
                },
                "second_path": {
                    "type": "string",
                    "description": "Workspace-relative path of the updated file.",
                },
                "context_lines": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_CONTEXT_LINES,
                },
                "max_output_lines": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_OUTPUT_LINES,
                },
            },
            "required": ["first_path", "second_path"],
        },
    )


def register_workspace_diff_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the diff tool without replacing an existing tool."""

    tool = create_workspace_diff_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
