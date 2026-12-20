
"""Bounded, read-only duplicate-file detection for WelvoxDive."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from pathlib import Path

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


HASH_CHUNK_BYTES = 64 * 1024
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_HASH_BYTES = 256 * 1024 * 1024

DEFAULT_MAX_DEPTH = 6
MAX_DEPTH = 12
DEFAULT_MAX_ENTRIES = 500
MAX_ENTRIES = 1000


def _sha256_file(path: Path) -> str:
    """Hash a file incrementally using bounded memory."""

    digest = hashlib.sha256()

    try:
        with path.open("rb") as file_handle:
            for chunk in iter(
                lambda: file_handle.read(HASH_CHUNK_BYTES),
                b"",
            ):
                digest.update(chunk)
    except OSError as exc:
        raise WorkspaceError("Could not hash a workspace file.") from exc

    return digest.hexdigest()


def find_duplicate_workspace_files(
    workspace: Workspace,
    relative_path: str = ".",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> str:
    """Find files with identical sizes and SHA-256 hashes."""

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
        raise WorkspaceError("Duplicate scan target must be a directory.")

    files_by_size: dict[int, list[tuple[str, Path]]] = defaultdict(list)

    entries_seen = 0
    directories_seen = 0
    symlinks_skipped = 0
    truncated = False

    def walk(directory: Path, depth: int) -> None:
        nonlocal entries_seen
        nonlocal directories_seen
        nonlocal symlinks_skipped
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
                "Could not scan a workspace directory."
            ) from exc

        for item in entries:
            if entries_seen >= max_entries:
                truncated = True
                return

            entries_seen += 1

            if item.is_symlink():
                symlinks_skipped += 1
                continue

            if item.is_dir():
                directories_seen += 1

                if depth < max_depth:
                    walk(item, depth + 1)

                if truncated:
                    return

                continue

            if not item.is_file():
                continue

            try:
                size = item.stat().st_size
            except OSError as exc:
                raise WorkspaceError(
                    "Could not inspect a workspace file."
                ) from exc

            if size > MAX_FILE_BYTES:
                continue

            relative = item.relative_to(workspace.root).as_posix()
            files_by_size[size].append((relative, item))

    walk(root, 1)

    # Files with unique sizes cannot be identical.
    candidates = []

    for size, entries in files_by_size.items():
        if len(entries) > 1:
            candidates.extend(
                (size, relative, path)
                for relative, path in entries
            )

    candidates.sort(key=lambda item: item[1])

    hashed_bytes = 0
    hash_budget_reached = False
    hashes: dict[tuple[int, str], list[str]] = defaultdict(list)

    for size, relative, path in candidates:
        if hashed_bytes + size > MAX_TOTAL_HASH_BYTES:
            hash_budget_reached = True
            continue

        digest = _sha256_file(path)
        hashed_bytes += size
        hashes[(size, digest)].append(relative)

    duplicate_groups = [
        (size, digest, sorted(paths))
        for (size, digest), paths in hashes.items()
        if len(paths) > 1
    ]

    duplicate_groups.sort(
        key=lambda group: group[2][0].casefold()
    )

    output = [
        f"Workspace path: {relative_path}",
        f"Entries scanned: {entries_seen}",
        f"Directories scanned: {directories_seen}",
        f"Symbolic links skipped: {symlinks_skipped}",
        f"Bytes hashed: {hashed_bytes}",
        f"Duplicate groups: {len(duplicate_groups)}",
    ]

    if duplicate_groups:
        output.append("")
        output.append("Duplicates:")

        for index, (size, digest, paths) in enumerate(
            duplicate_groups,
            start=1,
        ):
            output.extend([
                f"Group {index}:",
                f"  Size: {size} bytes",
                f"  SHA-256: {digest}",
                *[f"  File: {path}" for path in paths],
            ])
    else:
        output.extend([
            "",
            "No duplicate files found in the hashed files.",
        ])

    if truncated:
        output.extend([
            "",
            f"Scan truncated at the {max_entries}-entry limit.",
        ])

    if hash_budget_reached:
        output.extend([
            "",
            "Hashing stopped for some candidates at the total byte limit.",
            "The duplicate results may be incomplete.",
        ])

    return "\n".join(output)


def create_workspace_duplicates_tool(workspace: Workspace) -> Tool:
    """Create a read-only duplicate-file detection tool."""

    return Tool(
        name="find_duplicate_workspace_files",
        description=(
            "Find identical files inside a workspace using file sizes "
            "and SHA-256 hashes. Supports bounded recursive scanning. "
            "Does not delete or modify files."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: find_duplicate_workspace_files(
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


def register_workspace_duplicates_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register duplicate detection without replacing an existing tool."""

    tool = create_workspace_duplicates_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
