
"""Bounded, read-only search for files inside a WelvoxDive workspace."""

from __future__ import annotations

import os
from pathlib import Path

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


MAX_SEARCH_RESULTS = 100
MAX_SEARCH_FILE_BYTES = 256_000
MAX_LINE_LENGTH = 300


def search_workspace(
    workspace: Workspace,
    query: str,
    relative_path: str = ".",
    max_results: int = 50,
) -> str:
    """Search filenames and UTF-8 text contents inside a workspace."""

    if not isinstance(query, str) or not query.strip():
        raise WorkspaceError("A non-empty search query is required.")

    if (
        not isinstance(max_results, int)
        or isinstance(max_results, bool)
        or not 1 <= max_results <= MAX_SEARCH_RESULTS
    ):
        raise WorkspaceError(
            f"max_results must be between 1 and {MAX_SEARCH_RESULTS}."
        )

    if relative_path == ".":
        start = workspace.root
    else:
        start = workspace.resolve(relative_path)

    if not start.exists() or not start.is_dir():
        raise WorkspaceError("Search directory does not exist.")

    needle = query.casefold()
    results: list[str] = []

    for current, directories, filenames in os.walk(
        start,
        topdown=True,
        followlinks=False,
    ):
        current_path = Path(current)

        # Do not traverse symbolic-link directories.
        directories[:] = sorted(
            name for name in directories
            if not (current_path / name).is_symlink()
        )

        for filename in sorted(filenames):
            file_path = current_path / filename

            if file_path.is_symlink() or not file_path.is_file():
                continue

            try:
                relative = file_path.relative_to(workspace.root).as_posix()
            except ValueError:
                continue

            if needle in filename.casefold():
                results.append(f"{relative} [filename match]")
                if len(results) >= max_results:
                    return "\n".join(results)

                continue

            try:
                if file_path.stat().st_size > min(
                    workspace.max_read_bytes,
                    MAX_SEARCH_FILE_BYTES,
                ):
                    continue

                with file_path.open("rb") as file:
                    raw = file.read(
                        min(workspace.max_read_bytes, MAX_SEARCH_FILE_BYTES) + 1
                    )

                if len(raw) > min(
                    workspace.max_read_bytes,
                    MAX_SEARCH_FILE_BYTES,
                ):
                    continue

                content = raw.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue

            for line_number, line in enumerate(content.splitlines(), start=1):
                if needle not in line.casefold():
                    continue

                snippet = line.strip()
                if len(snippet) > MAX_LINE_LENGTH:
                    snippet = snippet[:MAX_LINE_LENGTH] + "..."

                results.append(
                    f"{relative}:{line_number}: {snippet}"
                )

                if len(results) >= max_results:
                    return "\n".join(results)

    return "\n".join(results) if results else "(no matches)"


def create_workspace_search_tool(workspace: Workspace) -> Tool:
    """Create the read-only search tool for one workspace."""

    return Tool(
        name="search_workspace_files",
        description=(
            "Search filenames and UTF-8 text contents inside the workspace. "
            "Returns matching relative paths and line numbers. "
            "Read-only; large and binary files are skipped."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: search_workspace(
            workspace,
            params.get("query", ""),
            params.get("path", "."),
            params.get("max_results", 50),
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "path": {
                    "type": "string",
                    "description": "Optional relative directory; defaults to workspace root.",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_SEARCH_RESULTS,
                },
            },
            "required": ["query"],
        },
    )


def register_workspace_search_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the search tool without overwriting an existing tool."""

    tool = create_workspace_search_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
