
"""Tests for the bounded Python API surface mapper."""

from pathlib import Path

import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_python_api import (
    MAX_DEPTH,
    MAX_ENTRIES,
    create_workspace_python_api_tool,
    map_python_api,
    register_workspace_python_api_tool,
)


def write_file(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_maps_module_functions_and_signatures(tmp_path):
    write_file(
        tmp_path,
        "main.py",
        'def greet(name: str, count: int = 1) -> str:\n'
        '    """Return a greeting."""\n'
        '    return name\n',
    )

    result = map_python_api(Workspace(tmp_path))

    assert "def greet(name: str, count: int = 1) -> str" in result
    assert "Docstring: Return a greeting." in result
    assert "Line: 1" in result


def test_maps_classes_bases_and_methods(tmp_path):
    write_file(
        tmp_path,
        "models.py",
        'class User(BaseModel):\n'
        '    """A user record."""\n'
        '    def save(self, force: bool = False) -> None:\n'
        '        """Save this user."""\n'
        '        pass\n',
    )

    result = map_python_api(Workspace(tmp_path))

    assert "class User(BaseModel)" in result
    assert "def save(self, force: bool = False) -> None" in result
    assert "Docstring: A user record." in result
    assert "Docstring: Save this user." in result


def test_maps_async_functions_and_methods(tmp_path):
    write_file(
        tmp_path,
        "async_api.py",
        "async def fetch(url: str):\n"
        "    pass\n"
        "class Client:\n"
        "    async def connect(self):\n"
        "        pass\n",
    )

    result = map_python_api(Workspace(tmp_path))

    assert "async def fetch(url: str)" in result
    assert "async def connect(self)" in result


def test_maps_decorators(tmp_path):
    write_file(
        tmp_path,
        "decorated.py",
        "@staticmethod\n"
        "def build():\n"
        "    pass\n"
        "@dataclass\n"
        "class Record:\n"
        "    pass\n",
    )

    result = map_python_api(Workspace(tmp_path))

    assert "Decorators: staticmethod" in result
    assert "Decorators: dataclass" in result


def test_maps_positional_only_and_keyword_only_arguments(tmp_path):
    write_file(
        tmp_path,
        "signature.py",
        "def sample(first, /, second, *items, enabled=True, **options):\n"
        "    pass\n",
    )

    result = map_python_api(Workspace(tmp_path))

    assert "first, /, second, *items, enabled = True, **options" in result


def test_reports_module_docstring(tmp_path):
    write_file(
        tmp_path,
        "documented.py",
        '"""Module overview."""\n'
        "VALUE = 1\n",
    )

    result = map_python_api(Workspace(tmp_path))

    assert "Module docstring: Module overview." in result


def test_reports_files_without_api_definitions(tmp_path):
    write_file(tmp_path, "constants.py", "VALUE = 42\n")

    result = map_python_api(Workspace(tmp_path))

    assert "API definitions: (none)" in result


def test_syntax_error_does_not_stop_other_files(tmp_path):
    write_file(tmp_path, "broken.py", "def broken(:\n")
    write_file(tmp_path, "valid.py", "def works():\n    pass\n")

    result = map_python_api(Workspace(tmp_path))

    assert "broken.py:" in result
    assert "def works()" in result


def test_reports_scanned_file_paths(tmp_path):
    write_file(tmp_path, "package/main.py", "def run():\n    pass\n")

    result = map_python_api(Workspace(tmp_path))

    assert "package/main.py" in result


def test_can_scan_subdirectory_only(tmp_path):
    write_file(tmp_path, "project/main.py", "def run():\n    pass\n")
    write_file(tmp_path, "other/extra.py", "def hidden():\n    pass\n")

    result = map_python_api(Workspace(tmp_path), relative_path="project")

    assert "project/main.py" in result
    assert "other/extra.py" not in result
    assert "def run()" in result
    assert "def hidden()" not in result


def test_max_depth_limits_nested_directories(tmp_path):
    write_file(tmp_path, "root.py", "def root():\n    pass\n")
    write_file(tmp_path, "one/two/deep.py", "def deep():\n    pass\n")

    result = map_python_api(Workspace(tmp_path), max_depth=1)

    assert "root.py" in result
    assert "deep.py" not in result
    assert "def root()" in result
    assert "def deep()" not in result


def test_entry_limit_reports_truncation(tmp_path):
    for name in ("one.py", "two.py", "three.py"):
        write_file(tmp_path, name, "def run():\n    pass\n")

    result = map_python_api(Workspace(tmp_path), max_entries=1)

    assert "Scan truncated by a safety limit: yes" in result


@pytest.mark.parametrize(
    ("max_depth", "max_entries"),
    [
        (0, 10),
        (MAX_DEPTH + 1, 10),
        (1, 0),
        (1, MAX_ENTRIES + 1),
        (True, 10),
        (1, False),
    ],
)
def test_rejects_invalid_limits(tmp_path, max_depth, max_entries):
    with pytest.raises(WorkspaceError):
        map_python_api(
            Workspace(tmp_path),
            max_depth=max_depth,
            max_entries=max_entries,
        )


def test_rejects_missing_directory(tmp_path):
    with pytest.raises(WorkspaceError):
        map_python_api(Workspace(tmp_path), relative_path="missing")


def test_rejects_file_as_scan_root(tmp_path):
    write_file(tmp_path, "file.py", "pass\n")

    with pytest.raises(WorkspaceError):
        map_python_api(Workspace(tmp_path), relative_path="file.py")


def test_rejects_path_traversal(tmp_path):
    with pytest.raises(WorkspaceError):
        map_python_api(Workspace(tmp_path), relative_path="../outside")


def test_skips_symlinked_python_files(tmp_path):
    outside = tmp_path.parent / "outside_api.py"
    outside.write_text("def secret():\n    pass\n", encoding="utf-8")

    link = tmp_path / "linked.py"

    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable.")

    write_file(tmp_path, "main.py", "def safe():\n    pass\n")

    result = map_python_api(Workspace(tmp_path))

    assert "linked.py" not in result
    assert "outside_api.py" not in result
    assert "def safe()" in result
    assert "def secret()" not in result


def test_does_not_modify_workspace_files(tmp_path):
    source = write_file(tmp_path, "main.py", "def run():\n    pass\n")
    original = source.read_bytes()

    map_python_api(Workspace(tmp_path))

    assert source.read_bytes() == original


def test_tool_is_read_only_and_has_expected_name(tmp_path):
    tool = create_workspace_python_api_tool(Workspace(tmp_path))

    assert tool.name == "map_python_api"
    assert tool.kind is ActionKind.READ_FILE
    assert "max_depth" in tool.parameters["properties"]
    assert "max_entries" in tool.parameters["properties"]


def test_tool_runs_api_scan(tmp_path):
    write_file(tmp_path, "main.py", "def run():\n    pass\n")

    tool = create_workspace_python_api_tool(Workspace(tmp_path))
    result = tool.run({})

    assert "Python API Surface Map" in result
    assert "def run()" in result


def test_registers_tool_once(tmp_path):
    registry = ToolRegistry()
    workspace = Workspace(tmp_path)

    tool = register_workspace_python_api_tool(registry, workspace)

    assert tool.name == "map_python_api"
    assert tool.name in registry.names()
    assert len(registry) == 1


def test_registration_rejects_duplicate_tool(tmp_path):
    registry = ToolRegistry()
    workspace = Workspace(tmp_path)

    register_workspace_python_api_tool(registry, workspace)

    with pytest.raises(ValueError, match="map_python_api"):
        register_workspace_python_api_tool(registry, workspace)

    assert len(registry) == 1
