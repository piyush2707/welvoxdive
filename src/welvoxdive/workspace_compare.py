
"""Bounded, read-only comparison of workspace file contents."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


HASH_CHUNK_BYTES = 64 * 1024
MAX_COMPARE_BYTES = 64 * 1024 * 1024


def _fingerprint(path: Path) -> tuple[int, str]:
    """Return file size and SHA-256 digest using bounded memory."""

    digest = hashlib.sha256()
    bytes_read = 0

    try:
        with path.open("rb") as file_handle:
            while True:
                chunk = file_handle.read(HASH_CHUNK_BYTES)

                if not chunk:
                    break

                bytes_read += len(chunk)

                if bytes_read > MAX_COMPARE_BYTES:
                    raise WorkspaceError(
                        "File exceeds the comparison size limit."
                    )

                digest.update(chunk)

    except WorkspaceError:
        raise
    except OSError as exc:
        raise WorkspaceError(
            "Could not read a file during comparison."
        ) from exc

    return bytes_read, digest.hexdigest()


def compare_workspace_files(
    workspace: Workspace,
    first_path: str,
    second_path: str,
) -> str:
    """Compare two workspace files using their sizes and SHA-256 hashes."""

    first = workspace.resolve(first_path)
    second = workspace.resolve(second_path)

    for path in (first, second):
        if path.is_symlink():
            raise WorkspaceError("Symbolic links are not allowed.")

        if not path.exists() or not path.is_file():
            raise WorkspaceError(
                "Both comparison targets must be existing regular files."
            )

        try:
            if path.stat().st_size > MAX_COMPARE_BYTES:
                raise WorkspaceError(
                    "File exceeds the comparison size limit."
                )
        except OSError as exc:
            raise WorkspaceError(
                "Could not inspect a comparison file."
            ) from exc

    first_size, first_hash = _fingerprint(first)
    second_size, second_hash = _fingerprint(second)

    identical = (
        first_size == second_size
        and first_hash == second_hash
    )

    return "\n".join([
        f"First file: {first_path}",
        f"First size bytes: {first_size}",
        f"First SHA-256: {first_hash}",
        "",
        f"Second file: {second_path}",
        f"Second size bytes: {second_size}",
        f"Second SHA-256: {second_hash}",
        "",
        f"Identical content: {'yes' if identical else 'no'}",
    ])


def create_workspace_compare_tool(workspace: Workspace) -> Tool:
    """Create a read-only workspace file comparison tool."""

    return Tool(
        name="compare_workspace_files",
        description=(
            "Compare the contents of two workspace files, including "
            "binary files. Reports their sizes, SHA-256 hashes, and "
            "whether their contents are identical. Read-only and bounded."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: compare_workspace_files(
            workspace,
            params.get("first_path", ""),
            params.get("second_path", ""),
        ),
        parameters={
            "type": "object",
            "properties": {
                "first_path": {
                    "type": "string",
                    "description": "Workspace-relative path of the first file.",
                },
                "second_path": {
                    "type": "string",
                    "description": "Workspace-relative path of the second file.",
                },
            },
            "required": ["first_path", "second_path"],
        },
    )


def register_workspace_compare_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the comparison tool without overwriting an existing tool."""

    tool = create_workspace_compare_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
