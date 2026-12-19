"""Workspace-confined filesystem tools for WelvoxDive."""

from __future__ import annotations

import hashlib
import shutil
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

    def create_directory(self, relative_path: str) -> str:
        """Create a directory inside the workspace without overwriting anything."""
        path = self.resolve(relative_path)

        if path.exists():
            raise WorkspaceError("Directory path already exists.")

        try:
            path.mkdir(parents=True, exist_ok=False)
        except OSError as exc:
            raise WorkspaceError("Could not create the workspace directory.") from exc

        path = self.resolve(relative_path)

        if not path.is_dir():
            raise WorkspaceError("Directory creation could not be verified.")

        return f"Created directory {relative_path}."

    def delete_file(self, relative_path: str) -> str:
        path = self.resolve(relative_path)

        if not path.exists() or not path.is_file():
            raise WorkspaceError("A regular file to delete is required.")

        path.unlink()
        return f"Deleted {relative_path}."

    @staticmethod
    def _file_hash(path: Path) -> str:
        digest = hashlib.sha256()

        with path.open("rb") as file_handle:
            for chunk in iter(lambda: file_handle.read(64 * 1024), b""):
                digest.update(chunk)

        return digest.hexdigest()

    def copy_file(self, source: str, destination: str) -> str:
        source_path = self.resolve(source)
        destination_path = self.resolve(destination)

        if source_path == destination_path:
            raise WorkspaceError("Source and destination are identical.")

        if not source_path.exists() or not source_path.is_file():
            raise WorkspaceError("Source must be an existing regular file.")

        if destination_path.exists():
            raise WorkspaceError("Destination already exists.")

        destination_path.parent.mkdir(parents=True, exist_ok=True)

        source_path = self.resolve(source)
        destination_path = self.resolve(destination)

        if not source_path.exists() or not source_path.is_file():
            raise WorkspaceError("Source file is no longer available.")

        if destination_path.exists():
            raise WorkspaceError("Destination already exists.")

        try:
            source_hash = self._file_hash(source_path)

            with source_path.open("rb") as source_file:
                with destination_path.open("xb") as destination_file:
                    shutil.copyfileobj(source_file, destination_file)

            destination_hash = self._file_hash(destination_path)

            if destination_hash != source_hash:
                destination_path.unlink(missing_ok=True)
                raise WorkspaceError("Copied file failed integrity verification.")

        except WorkspaceError:
            raise
        except OSError as exc:
            raise WorkspaceError("Could not copy the workspace file.") from exc

        return f"Copied {source} to {destination} (sha256:{source_hash})."

    def move_file(self, source: str, destination: str) -> str:
        source_path = self.resolve(source)
        destination_path = self.resolve(destination)

        if source_path == destination_path:
            raise WorkspaceError("Source and destination are identical.")

        if not source_path.exists() or not source_path.is_file():
            raise WorkspaceError("Source must be an existing regular file.")

        if destination_path.exists():
            raise WorkspaceError("Destination already exists.")

        destination_path.parent.mkdir(parents=True, exist_ok=True)

        source_path = self.resolve(source)
        destination_path = self.resolve(destination)

        if not source_path.exists() or not source_path.is_file():
            raise WorkspaceError("Source file is no longer available.")

        if destination_path.exists():
            raise WorkspaceError("Destination already exists.")

        try:
            source_hash = self._file_hash(source_path)
            source_path.rename(destination_path)
        except OSError as exc:
            raise WorkspaceError("Could not move the workspace file.") from exc

        return f"Moved {source} to {destination} (sha256:{source_hash})."


def create_workspace_tools(workspace: Workspace) -> tuple[Tool, ...]:
    """Create tools bound to a specific workspace."""

    return (
        Tool(
            name="read_workspace_file",
            description="Read a UTF-8 text file inside the configured workspace.",
            kind=ActionKind.READ_FILE,
            run=lambda p: workspace.read_text(p.get("path", "")),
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
            run=lambda p: workspace.write_text(
                p.get("path", ""),
                p.get("content", ""),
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
            run=lambda p: workspace.list_directory(p.get("path", ".")),
            parameters={
                "type": "object",
                "properties": {"path": {"type": "string"}},
            },
        ),
        Tool(
            name="create_workspace_directory",
            description="Create a directory inside the workspace. Requires approval.",
            kind=ActionKind.WRITE_FILE,
            run=lambda p: workspace.create_directory(p.get("path", "")),
            parameters={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        ),
        Tool(
            name="delete_workspace_file",
            description="Delete a regular file inside the workspace. Requires approval.",
            kind=ActionKind.DELETE_FILE,
            run=lambda p: workspace.delete_file(p.get("path", "")),
            parameters={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        ),
        Tool(
            name="copy_workspace_file",
            description="Copy a regular file inside the workspace. Requires approval.",
            kind=ActionKind.COPY_FILE,
            run=lambda p: workspace.copy_file(
                p.get("source", ""),
                p.get("destination", ""),
            ),
            parameters={
                "type": "object",
                "properties": {
                    "source": {"type": "string"},
                    "destination": {"type": "string"},
                },
                "required": ["source", "destination"],
            },
        ),
        Tool(
            name="move_workspace_file",
            description="Move a regular file inside the workspace. Requires approval.",
            kind=ActionKind.MOVE_FILE,
            run=lambda p: workspace.move_file(
                p.get("source", ""),
                p.get("destination", ""),
            ),
            parameters={
                "type": "object",
                "properties": {
                    "source": {"type": "string"},
                    "destination": {"type": "string"},
                },
                "required": ["source", "destination"],
            },
        ),
    )


def register_workspace_tools(
    registry: ToolRegistry,
    workspace: Workspace,
) -> tuple[Tool, ...]:
    """Register workspace tools without partially registering on name conflicts."""

    tools = create_workspace_tools(workspace)
    existing = set(registry.names())
    conflicts = [tool.name for tool in tools if tool.name in existing]

    if conflicts:
        raise ValueError(
            "Workspace tool name conflict: " + ", ".join(conflicts)
        )

    for tool in tools:
        registry.register(tool)

    return tools
