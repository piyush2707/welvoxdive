
"""Bounded, read-only SHA-256 fingerprints for workspace files."""

from __future__ import annotations

import hashlib

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


HASH_CHUNK_BYTES = 64 * 1024
MAX_HASH_BYTES = 64 * 1024 * 1024


def fingerprint_workspace_file(
    workspace: Workspace,
    relative_path: str,
) -> str:
    """Calculate a SHA-256 fingerprint for one workspace file."""

    path = workspace.resolve(relative_path)

    if path.is_symlink():
        raise WorkspaceError("Symbolic links are not allowed.")

    if not path.exists() or not path.is_file():
        raise WorkspaceError(
            "Fingerprint target must be an existing regular file."
        )

    try:
        size = path.stat().st_size
    except OSError as exc:
        raise WorkspaceError("Could not inspect the file.") from exc

    if size > MAX_HASH_BYTES:
        raise WorkspaceError(
            f"File exceeds the {MAX_HASH_BYTES}-byte fingerprint limit."
        )

    digest = hashlib.sha256()
    bytes_read = 0

    try:
        with path.open("rb") as file_handle:
            while True:
                chunk = file_handle.read(HASH_CHUNK_BYTES)

                if not chunk:
                    break

                bytes_read += len(chunk)

                if bytes_read > MAX_HASH_BYTES:
                    raise WorkspaceError(
                        "File exceeded the fingerprint limit while reading."
                    )

                digest.update(chunk)

    except WorkspaceError:
        raise
    except OSError as exc:
        raise WorkspaceError("Could not fingerprint the file.") from exc

    return "\n".join([
        f"File: {relative_path}",
        f"Size bytes: {bytes_read}",
        f"SHA-256: {digest.hexdigest()}",
    ])


def create_workspace_fingerprint_tool(workspace: Workspace) -> Tool:
    """Create a read-only workspace fingerprint tool."""

    return Tool(
        name="fingerprint_workspace_file",
        description=(
            "Calculate the SHA-256 fingerprint and byte size of a "
            "workspace file. Useful for checking file integrity and "
            "comparing file contents. Read-only; files larger than "
            "the configured hard limit are rejected."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: fingerprint_workspace_file(
            workspace,
            params.get("path", ""),
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Workspace-relative file path.",
                },
            },
            "required": ["path"],
        },
    )


def register_workspace_fingerprint_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the fingerprint tool without overwriting another tool."""

    tool = create_workspace_fingerprint_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
