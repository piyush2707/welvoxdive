
"""Bounded, read-only Python import mapping for a WelvoxDive workspace."""

from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

from .actions import ActionKind
from .filesystem import Workspace, WorkspaceError
from .tools import Tool, ToolRegistry


DEFAULT_MAX_DEPTH = 6
MAX_DEPTH = 12
DEFAULT_MAX_ENTRIES = 500
MAX_ENTRIES = 1000
MAX_PYTHON_FILE_BYTES = 256_000
MAX_TOTAL_SOURCE_BYTES = 5_000_000


def _validate_limit(value: int, name: str, maximum: int) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 1 <= value <= maximum
    ):
        raise WorkspaceError(f"{name} must be between 1 and {maximum}.")


def _module_parts(relative: Path) -> tuple[str, ...]:
    parts = list(relative.with_suffix("").parts)

    if parts and parts[-1] == "__init__":
        parts.pop()

    return tuple(parts)


def _format_list(title: str, values: set[str]) -> list[str]:
    lines = [f"{title}:"]

    if values:
        lines.extend(f"  - {value}" for value in sorted(values))
    else:
        lines.append("  (none)")

    return lines


def map_python_dependencies(
    workspace: Workspace,
    relative_path: str = ".",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> str:
    """Map local, standard-library and third-party imports in Python files."""

    _validate_limit(max_depth, "max_depth", MAX_DEPTH)
    _validate_limit(max_entries, "max_entries", MAX_ENTRIES)

    if relative_path == ".":
        start = workspace.root
    else:
        start = workspace.resolve(relative_path)

    if not start.exists() or not start.is_dir():
        raise WorkspaceError(
            "Python dependency scan directory does not exist."
        )

    module_files: dict[str, str] = {}
    python_files: list[Path] = []
    entry_count = 0
    truncated = False

    for current, directories, filenames in os.walk(
        start,
        topdown=True,
        followlinks=False,
    ):
        current_path = Path(current)

        try:
            current_path.relative_to(workspace.root)
            scan_depth = len(current_path.relative_to(start).parts)
        except ValueError:
            directories[:] = []
            continue

        directories[:] = sorted(
            name
            for name in directories
            if not (current_path / name).is_symlink()
        )

        if scan_depth >= max_depth:
            if directories:
                truncated = True
            directories[:] = []

        for _name in directories:
            entry_count += 1
            if entry_count >= max_entries:
                truncated = True
                directories[:] = []
                break

        for filename in sorted(filenames):
            entry_count += 1

            if entry_count > max_entries:
                truncated = True
                break

            if not filename.endswith(".py"):
                continue

            file_path = current_path / filename

            if file_path.is_symlink() or not file_path.is_file():
                continue

            try:
                workspace_relative = file_path.relative_to(
                    workspace.root
                ).as_posix()
                workspace.resolve(workspace_relative)
            except (ValueError, WorkspaceError):
                continue

            scan_relative = file_path.relative_to(start)
            python_files.append(file_path)

            module_name = ".".join(_module_parts(scan_relative))

            if module_name:
                module_files[module_name] = workspace_relative

        if truncated:
            break

    python_files.sort(
        key=lambda item: item.relative_to(workspace.root).as_posix()
    )

    local_edges: dict[str, set[str]] = {}
    standard_imports: set[str] = set()
    third_party_imports: set[str] = set()
    unresolved_relative: set[str] = set()
    syntax_errors: list[str] = []
    skipped_files: list[str] = []
    scanned_paths: list[str] = []
    total_source_bytes = 0
    scanned_files = 0

    stdlib_names = getattr(sys, "stdlib_module_names", frozenset())

    def classify_absolute(source: str, module_name: str) -> None:
        if not module_name:
            return

        parts = module_name.split(".")
        root_name = parts[0]

        target = module_files.get(module_name)

        if target is None:
            target = module_files.get(root_name)

        if target is not None:
            local_edges.setdefault(source, set()).add(target)
        elif root_name in stdlib_names:
            standard_imports.add(root_name)
        else:
            third_party_imports.add(root_name)

    for file_path in python_files:
        source = file_path.relative_to(workspace.root).as_posix()

        try:
            size = file_path.stat().st_size
        except OSError:
            skipped_files.append(
                f"{source} (could not read file metadata)"
            )
            continue

        if size > MAX_PYTHON_FILE_BYTES:
            skipped_files.append(
                f"{source} (file exceeds size limit)"
            )
            continue

        if total_source_bytes + size > MAX_TOTAL_SOURCE_BYTES:
            skipped_files.append(
                f"{source} (total source limit reached)"
            )
            truncated = True
            break

        try:
            workspace.resolve(source)
            raw = file_path.read_bytes()
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError, WorkspaceError):
            skipped_files.append(
                f"{source} (not readable UTF-8 text)"
            )
            continue

        if len(raw) > MAX_PYTHON_FILE_BYTES:
            skipped_files.append(
                f"{source} (file exceeds size limit)"
            )
            continue

        total_source_bytes += len(raw)
        scanned_files += 1
        scanned_paths.append(source)

        try:
            tree = ast.parse(text, filename=source)
        except SyntaxError as exc:
            syntax_errors.append(
                f"{source}:{exc.lineno or 0}: {exc.msg}"
            )
            continue

        source_parts = _module_parts(
            file_path.relative_to(start)
        )

        if file_path.name == "__init__.py":
            current_package = source_parts
        else:
            current_package = source_parts[:-1]

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    classify_absolute(source, alias.name)

            elif isinstance(node, ast.ImportFrom):
                if node.level == 0:
                    base = node.module or ""
                    resolved: set[str] = set()

                    if base in module_files:
                        resolved.add(module_files[base])

                    for alias in node.names:
                        if alias.name == "*":
                            continue

                        candidate = (
                            f"{base}.{alias.name}"
                            if base
                            else alias.name
                        )

                        if candidate in module_files:
                            resolved.add(module_files[candidate])

                    if resolved:
                        local_edges.setdefault(
                            source, set()
                        ).update(resolved)
                    elif base:
                        classify_absolute(source, base)
                    else:
                        for alias in node.names:
                            classify_absolute(
                                source,
                                alias.name,
                            )

                    continue

                ascend = node.level - 1

                if ascend > len(current_package):
                    unresolved_relative.add(
                        f"{source}: from {'.' * node.level}"
                        f"{node.module or ''} import ..."
                    )
                    continue

                base_parts = current_package[
                    : len(current_package) - ascend
                ]

                if node.module:
                    base_parts += tuple(node.module.split("."))

                base_name = ".".join(base_parts)
                resolved: set[str] = set()

                if base_name and base_name in module_files:
                    resolved.add(module_files[base_name])

                for alias in node.names:
                    if alias.name == "*":
                        continue

                    candidate_parts = base_parts + (alias.name,)
                    candidate_name = ".".join(candidate_parts)

                    if candidate_name in module_files:
                        resolved.add(module_files[candidate_name])

                if resolved:
                    local_edges.setdefault(
                        source, set()
                    ).update(resolved)
                else:
                    unresolved_relative.add(
                        f"{source}: from {'.' * node.level}"
                        f"{node.module or ''} import "
                        + ", ".join(
                            alias.name for alias in node.names
                        )
                    )

    lines = [
        "Python Dependency Map",
        "=====================",
        f"Scan directory: {relative_path}",
        f"Python files discovered: {len(python_files)}",
        f"Python files scanned: {scanned_files}",
        f"Source bytes read: {total_source_bytes}",
        "",
        "Scanned files:",
    ]

    if scanned_paths:
        lines.extend(
            f"  - {path}" for path in sorted(scanned_paths)
        )
    else:
        lines.append("  (none)")

    lines.extend([
        "",
        "Local file dependencies:",
    ])

    if local_edges:
        for source in sorted(local_edges):
            lines.append(f"  {source}")
            for target in sorted(local_edges[source]):
                lines.append(f"    -> {target}")
    else:
        lines.append("  (none found)")

    lines.append("")
    lines.extend(
        _format_list(
            "Standard-library imports",
            standard_imports,
        )
    )

    lines.append("")
    lines.extend(
        _format_list(
            "Third-party imports",
            third_party_imports,
        )
    )

    lines.append("")
    lines.extend(
        _format_list(
            "Unresolved relative imports",
            unresolved_relative,
        )
    )

    lines.append("")
    lines.append("Syntax errors:")

    if syntax_errors:
        lines.extend(
            f"  - {item}" for item in sorted(syntax_errors)
        )
    else:
        lines.append("  (none)")

    lines.append("")
    lines.append("Skipped files:")

    if skipped_files:
        lines.extend(
            f"  - {item}" for item in sorted(skipped_files)
        )
    else:
        lines.append("  (none)")

    lines.append("")
    lines.append(
        "Scan truncated by a safety limit: "
        + ("yes" if truncated else "no")
    )

    return "\n".join(lines)


def create_workspace_python_dependencies_tool(
    workspace: Workspace,
) -> Tool:
    """Create the read-only Python dependency mapper tool."""

    return Tool(
        name="map_python_dependencies",
        description=(
            "Inspect Python files in the workspace and map local imports, "
            "standard-library imports, third-party imports and syntax errors. "
            "Read-only and bounded by depth, entry and file-size limits."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: map_python_dependencies(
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
                    "description": (
                        "Optional relative directory; defaults to workspace root."
                    ),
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


def register_workspace_python_dependencies_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the mapper without overwriting an existing tool."""

    tool = create_workspace_python_dependencies_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(
            f"Workspace tool name conflict: {tool.name}"
        )

    registry.register(tool)
    return tool
