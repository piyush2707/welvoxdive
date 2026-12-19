"""Workspace-confined filesystem tools for WelvoxDive."""

from __future__ import annotations

from pathlib import Path

from .actions import ActionKind
from .tools import Tool, ToolRegistry


class WorkspaceError(Exception):
    """A filesystem request is invalid or outside the workspace."""


class Workspace:
    """A filesystem workspace with path traversal and symlink checks."""

    def __init__(self, root: str | Path, max_read_bytes: int = 1_000_000):
        self.root = Path(root).expanduser().resolve()

        if not self.root.exists() or not self.root.is_dir():
            raise WorkspaceError("Workspace root must be an existing directory.")

        if max_read_bytes < 1:
            raise ValueError("max_read_bytes must be positive.")

        self.max_read_bytes = max_read_bytes

    def resolve(self, relative_path: str) -> Path:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise WorkspaceError("A relative file path is required.")

        candidate = Path(relative_path)

        if candidate.is_absolute() or ".." in candidate.parts:
            raise WorkspaceError("Absolute paths and parent traversal are forbidden.")

        if not candidate.parts:
            raise WorkspaceError("A file path is required.")

        current = self.root

        for part in candidate.parts:
            current = current / part

            if current.is_symlink():
                raise WorkspaceError("Symbolic links are not allowed.")

        try:
            current.resolve(strict=False).relative_to(self.root)
        except ValueError:
            raise WorkspaceError("Path escapes the workspace.") from None

        return current

    def read_text(self, relative_path: str) -> str:
        path = self.resolve(relative_path)

        if not path.exists() or not path.is_file():
            raise WorkspaceError("File does not exist.")

        if path.stat().st_size > self.max_read_bytes:
            raise WorkspaceError("File exceeds the configured read limit.")

        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise WorkspaceError("File is not valid UTF-8 text.") from None

    def write_text(self, relative_path: str, content: str) -> str:
        if not isinstance(content, str):
            raise WorkspaceError("File content must be text.")

        path = self.resolve(relative_path)

        if path.exists() and not path.is_file():
            raise WorkspaceError("Target is not a regular file.")

        path.parent.mkdir(parents=True, exist_ok=True)
        path = self.resolve(relative_path)

        path.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} characters to {relative_path}."

    def list_directory(self, relative_path: str = ".") -> str:
        if relative_path == ".":
            path = self.root
        else:
            path = self.resolve(relative_path)

        if not path.exists() or not path.is_dir():
            raise WorkspaceError("Directory does not exist.")

        entries = []

        for item in sorted(path.iterdir(), key=lambda entry: entry.name):
            if item.is_symlink():
                kind = "symlink"
            elif item.is_dir():
                kind = "directory"
            elif item.is_file():
                kind = "file"
            else:
                kind = "other"

            entries.append(f"{kind}: {item.name}")

        return "\n".join(entries) if entries else "(empty directory)"


def create_workspace_tools(workspace: Workspace) -> tuple[Tool, ...]:
    """Create tools bound to a specific workspace."""

    return (
        Tool(
            name="read_workspace_file",
            description="Read a UTF-8 text file inside the configured workspace.",
            kind=ActionKind.READ_FILE,
            run=lambda params: workspace.read_text(params.get("path", "")),
            parameters={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        ),
        Tool(
            name="write_workspace_file",
            description="Write a UTF-8 text file inside the configured workspace.",
            kind=ActionKind.WRITE_FILE,
            run=lambda params: workspace.write_text(
                params.get("path", ""),
                params.get("content", ""),
            ),
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        ),
        Tool(
            name="list_workspace_directory",
            description="List files and folders inside the configured workspace.",
            kind=ActionKind.READ_FILE,
            run=lambda params: workspace.list_directory(params.get("path", ".")),
            parameters={
                "type": "object",
                "properties": {"path": {"type": "string"}},
            },
        ),
    )


def register_workspace_tools(
    registry: ToolRegistry,
    workspace: Workspace,
) -> tuple[Tool, ...]:
    """Register workspace tools in a registry and return the registered tools.

    Existing name conflicts are checked before registration so this helper
    does not partially register a workspace tool set.
    """

    tools = create_workspace_tools(workspace)
    existing = set(registry.names())
    conflicts = [tool.name for tool in tools if tool.name in existing]

    if conflicts:
        names = ", ".join(conflicts)
        raise ValueError(f"Workspace tool name conflict: {names}")

    for tool in tools:
        registry.register(tool)

    return tools
