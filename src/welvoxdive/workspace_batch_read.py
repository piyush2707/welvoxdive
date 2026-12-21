
"""Bounded, read-only batch file reading for WelvoxDive workspaces."""

from __future__ import annotations

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


MAX_PATHS = 20
DEFAULT_MAX_FILE_BYTES = 32_000
MAX_FILE_BYTES = 64_000
DEFAULT_MAX_TOTAL_BYTES = 128_000
MAX_TOTAL_BYTES = 256_000


def _validate_limit(
    value: int,
    name: str,
    maximum: int,
) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 1 <= value <= maximum
    ):
        raise WorkspaceError(
            f"{name} must be between 1 and {maximum}."
        )


def read_workspace_files(
    workspace: Workspace,
    paths: list[str],
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
) -> str:
    """Read multiple UTF-8 workspace files within strict byte limits."""

    _validate_limit(
        max_file_bytes,
        "max_file_bytes",
        MAX_FILE_BYTES,
    )
    _validate_limit(
        max_total_bytes,
        "max_total_bytes",
        MAX_TOTAL_BYTES,
    )

    if not isinstance(paths, list) or not paths:
        raise WorkspaceError("At least one file path is required.")

    if len(paths) > MAX_PATHS:
        raise WorkspaceError(
            f"A maximum of {MAX_PATHS} file paths is allowed."
        )

    if any(not isinstance(path, str) or not path.strip() for path in paths):
        raise WorkspaceError("Every file path must be a non-empty string.")

    if len(set(paths)) != len(paths):
        raise WorkspaceError("Duplicate file paths are not allowed.")

    output: list[str] = []
    bytes_used = 0

    for relative_path in paths:
        remaining = max_total_bytes - bytes_used

        if remaining <= 0:
            output.extend([
                "",
                f"File: {relative_path}",
                "[Skipped: total byte limit reached.]",
            ])
            continue

        path = workspace.resolve(relative_path)

        if not path.exists() or not path.is_file():
            raise WorkspaceError(
                f"File does not exist or is not a regular file: {relative_path}"
            )

        file_limit = min(
            max_file_bytes,
            workspace.max_read_bytes,
            remaining,
        )

        try:
            with path.open("rb") as file_handle:
                raw = file_handle.read(file_limit + 1)
        except OSError as exc:
            raise WorkspaceError(
                f"Could not read workspace file: {relative_path}"
            ) from exc

        truncated = len(raw) > file_limit

        if truncated:
            raw = raw[:file_limit]

        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            # A byte limit can split a valid multi-byte UTF-8 character.
            # Trim only an incomplete character at the end of truncated data.
            if truncated and exc.end == len(raw):
                raw = raw[:exc.start]

                try:
                    content = raw.decode("utf-8")
                except UnicodeDecodeError as inner_exc:
                    raise WorkspaceError(
                        f"File is not valid UTF-8 text: {relative_path}"
                    ) from inner_exc
            else:
                raise WorkspaceError(
                    f"File is not valid UTF-8 text: {relative_path}"
                ) from exc

        bytes_used += len(raw)

        output.extend([
            f"File: {relative_path}",
            f"Bytes returned: {len(raw)}",
            content,
        ])

        if truncated:
            output.append(
                f"[File truncated at the {file_limit}-byte limit.]"
            )

    output.extend([
        "",
        f"Total bytes returned: {bytes_used}",
        f"Total byte limit: {max_total_bytes}",
    ])

    return "\n".join(output)


def create_workspace_batch_read_tool(
    workspace: Workspace,
) -> Tool:
    """Create a read-only tool for reading multiple workspace files."""

    return Tool(
        name="read_workspace_files",
        description=(
            "Read multiple UTF-8 text files from the workspace in one call. "
            "Accepts up to 20 relative file paths. Per-file and total byte "
            "limits prevent excessive output. Symbolic links and unsafe "
            "paths are rejected. Read-only."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: read_workspace_files(
            workspace,
            params.get("paths", []),
            params.get("max_file_bytes", DEFAULT_MAX_FILE_BYTES),
            params.get("max_total_bytes", DEFAULT_MAX_TOTAL_BYTES),
        ),
        parameters={
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": MAX_PATHS,
                },
                "max_file_bytes": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_FILE_BYTES,
                },
                "max_total_bytes": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_TOTAL_BYTES,
                },
            },
            "required": ["paths"],
        },
    )


def register_workspace_batch_read_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register batch reading without replacing an existing tool."""

    tool = create_workspace_batch_read_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
