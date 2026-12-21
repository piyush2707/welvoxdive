
"""Bounded, read-only Python API surface mapping for a WelvoxDive workspace."""

from __future__ import annotations

import ast
import os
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
MAX_DISPLAY_LENGTH = 160


def _validate_limit(value: int, name: str, maximum: int) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 1 <= value <= maximum
    ):
        raise WorkspaceError(f"{name} must be between 1 and {maximum}.")


def _short(value: str, limit: int = MAX_DISPLAY_LENGTH) -> str:
    value = " ".join(value.split())

    if len(value) > limit:
        return value[: limit - 3] + "..."

    return value


def _expression(node: ast.AST | None) -> str:
    if node is None:
        return ""

    try:
        return _short(ast.unparse(node), 120)
    except (ValueError, TypeError):
        return "<unavailable>"


def _argument_text(
    argument: ast.arg,
    default: ast.AST | None = None,
    prefix: str = "",
) -> str:
    result = prefix + argument.arg

    if argument.annotation is not None:
        result += ": " + _expression(argument.annotation)

    if default is not None:
        result += " = " + _expression(default)

    return result


def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = node.args
    positional = list(args.posonlyargs) + list(args.args)
    defaults: list[ast.AST | None] = (
        [None] * (len(positional) - len(args.defaults))
        + list(args.defaults)
    )

    parts: list[str] = []

    for index, argument in enumerate(positional):
        parts.append(_argument_text(argument, defaults[index]))

        if args.posonlyargs and index == len(args.posonlyargs) - 1:
            parts.append("/")

    if args.vararg is not None:
        parts.append(_argument_text(args.vararg, prefix="*"))
    elif args.kwonlyargs:
        parts.append("*")

    for argument, default in zip(args.kwonlyargs, args.kw_defaults):
        parts.append(_argument_text(argument, default))

    if args.kwarg is not None:
        parts.append(_argument_text(args.kwarg, prefix="**"))

    # Close the parameter list before adding the return annotation.
    signature = f"{node.name}({', '.join(parts)})"

    if node.returns is not None:
        signature += " -> " + _expression(node.returns)

    return signature


def _decorators(node: ast.AST) -> list[str]:
    values = getattr(node, "decorator_list", [])

    return [
        _expression(item)
        for item in values
    ]


def _docstring(node: ast.AST) -> str:
    value = ast.get_docstring(node, clean=True)

    if not value:
        return "(no docstring)"

    return _short(value.splitlines()[0])


def _class_bases(node: ast.ClassDef) -> str:
    values = [_expression(item) for item in node.bases]

    if node.keywords:
        values.extend(
            f"{item.arg}={_expression(item.value)}"
            for item in node.keywords
        )

    if not values:
        return ""

    return "(" + ", ".join(values) + ")"


def _describe_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    indent: str,
) -> list[str]:
    kind = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    lines = [
        f"{indent}{kind} {_format_signature(node)}",
        f"{indent}  Line: {node.lineno}",
        f"{indent}  Docstring: {_docstring(node)}",
    ]

    decorators = _decorators(node)

    if decorators:
        lines.append(f"{indent}  Decorators: " + ", ".join(decorators))

    return lines


def _describe_class(node: ast.ClassDef, indent: str) -> list[str]:
    lines = [
        f"{indent}class {node.name}{_class_bases(node)}",
        f"{indent}  Line: {node.lineno}",
        f"{indent}  Docstring: {_docstring(node)}",
    ]

    decorators = _decorators(node)

    if decorators:
        lines.append(f"{indent}  Decorators: " + ", ".join(decorators))

    methods = [
        item
        for item in node.body
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    if not methods:
        lines.append(f"{indent}  Methods: (none)")
    else:
        lines.append(f"{indent}  Methods:")

        for method in methods:
            lines.extend(_describe_function(method, indent + "    "))

    return lines


def map_python_api(
    workspace: Workspace,
    relative_path: str = ".",
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> str:
    """Describe Python modules, classes and callable definitions without execution."""

    _validate_limit(max_depth, "max_depth", MAX_DEPTH)
    _validate_limit(max_entries, "max_entries", MAX_ENTRIES)

    if relative_path == ".":
        start = workspace.root
    else:
        start = workspace.resolve(relative_path)

    if not start.exists() or not start.is_dir():
        raise WorkspaceError("Python API scan directory does not exist.")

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
            depth = len(current_path.relative_to(start).parts)
        except ValueError:
            directories[:] = []
            continue

        directories[:] = sorted(
            name
            for name in directories
            if not (current_path / name).is_symlink()
        )

        if depth >= max_depth:
            directories[:] = []

        filenames = sorted(filenames)

        for name in directories:
            entry_count += 1

            if entry_count > max_entries:
                truncated = True
                break

        if truncated:
            break

        for filename in filenames:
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
                relative = file_path.relative_to(workspace.root).as_posix()
                workspace.resolve(relative)
            except (ValueError, WorkspaceError):
                continue

            python_files.append(file_path)

        if truncated:
            break

    python_files.sort(
        key=lambda item: item.relative_to(workspace.root).as_posix()
    )

    scanned_files: list[str] = []
    skipped_files: list[str] = []
    syntax_errors: list[str] = []
    module_reports: list[list[str]] = []
    total_bytes = 0

    for file_path in python_files:
        relative = file_path.relative_to(workspace.root).as_posix()

        try:
            size = file_path.stat().st_size
        except OSError:
            skipped_files.append(f"{relative} (could not read metadata)")
            continue

        if size > MAX_PYTHON_FILE_BYTES:
            skipped_files.append(f"{relative} (file exceeds size limit)")
            continue

        if total_bytes + size > MAX_TOTAL_SOURCE_BYTES:
            skipped_files.append(f"{relative} (total source limit reached)")
            truncated = True
            break

        try:
            workspace.resolve(relative)
            raw = file_path.read_bytes()
            source = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError, WorkspaceError):
            skipped_files.append(f"{relative} (not readable UTF-8 text)")
            continue

        if len(raw) > MAX_PYTHON_FILE_BYTES:
            skipped_files.append(f"{relative} (file exceeds size limit)")
            continue

        total_bytes += len(raw)
        scanned_files.append(relative)

        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError as exc:
            syntax_errors.append(
                f"{relative}:{exc.lineno or 0}: {exc.msg}"
            )
            continue

        module_lines = [
            f"Module: {relative}",
            f"  Module docstring: {_docstring(tree)}",
        ]

        definitions = [
            item
            for item in tree.body
            if isinstance(
                item,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                ),
            )
        ]

        if not definitions:
            module_lines.append("  API definitions: (none)")
        else:
            module_lines.append("  API definitions:")

            for item in definitions:
                if isinstance(item, ast.ClassDef):
                    module_lines.extend(_describe_class(item, "    "))
                else:
                    module_lines.extend(_describe_function(item, "    "))

        module_reports.append(module_lines)

    lines = [
        "Python API Surface Map",
        "======================",
        f"Scan directory: {relative_path}",
        f"Python files discovered: {len(python_files)}",
        f"Python files scanned: {len(scanned_files)}",
        f"Source bytes read: {total_bytes}",
        "",
        "Scanned files:",
    ]

    if scanned_files:
        lines.extend(f"  - {item}" for item in scanned_files)
    else:
        lines.append("  (none)")

    lines.append("")

    if module_reports:
        for report in module_reports:
            lines.extend(report)
            lines.append("")
    else:
        lines.append("API definitions: (none found)")
        lines.append("")

    lines.append("Syntax errors:")

    if syntax_errors:
        lines.extend(f"  - {item}" for item in syntax_errors)
    else:
        lines.append("  (none)")

    lines.append("")
    lines.append("Skipped files:")

    if skipped_files:
        lines.extend(f"  - {item}" for item in skipped_files)
    else:
        lines.append("  (none)")

    lines.append("")
    lines.append(
        "Scan truncated by a safety limit: "
        + ("yes" if truncated else "no")
    )

    return "\n".join(lines)


def create_workspace_python_api_tool(workspace: Workspace) -> Tool:
    """Create the read-only Python API mapper tool."""

    return Tool(
        name="map_python_api",
        description=(
            "Inspect Python source files and report module-level functions, "
            "classes, methods, signatures, decorators, docstrings and line "
            "numbers. Uses AST parsing without importing or executing code. "
            "Read-only and bounded by scan limits."
        ),
        kind=ActionKind.READ_FILE,
        run=lambda params: map_python_api(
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


def register_workspace_python_api_tool(
    registry: ToolRegistry,
    workspace: Workspace,
) -> Tool:
    """Register the API mapper without overwriting an existing tool."""

    tool = create_workspace_python_api_tool(workspace)

    if tool.name in registry.names():
        raise ValueError(f"Workspace tool name conflict: {tool.name}")

    registry.register(tool)
    return tool
