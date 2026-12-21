
"""Tests for the bounded Python dependency mapper."""

from __future__ import annotations

from pathlib import Path

import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_python_dependencies import (
    create_workspace_python_dependencies_tool,
    map_python_dependencies,
    register_workspace_python_dependencies_tool,
)


def make_workspace(tmp_path: Path) -> Workspace:
    return Workspace(tmp_path)


def write_file(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_maps_local_absolute_and_relative_imports(tmp_path: Path) -> None:
    write_file(
        tmp_path,
        "app/__init__.py",
        "",
    )
    write_file(
        tmp_path,
        "app/main.py",
        "import app.core\nfrom . import helpers\n",
    )
    write_file(
        tmp_path,
        "app/core.py",
        "VALUE = 1\n",
    )
    write_file(
        tmp_path,
        "app/helpers.py",
        "VALUE = 2\n",
    )

    result = map_python_dependencies(make_workspace(tmp_path))

    assert "app/main.py" in result
    assert "-> app/core.py" in result
    assert "-> app/helpers.py" in result


def test_classifies_standard_library_and_third_party_imports(
    tmp_path: Path,
) -> None:
    write_file(
        tmp_path,
        "main.py",
        "import json\nfrom pathlib import Path\nimport requests\n",
    )

    result = map_python_dependencies(make_workspace(tmp_path))

    assert "Standard-library imports:" in result
    assert "  - json" in result
    assert "  - pathlib" in result
    assert "Third-party imports:" in result
    assert "  - requests" in result


def test_maps_from_package_import_submodule(tmp_path: Path) -> None:
    write_file(tmp_path, "pkg/__init__.py", "")
    write_file(tmp_path, "pkg/main.py", "from pkg import helpers\n")
    write_file(tmp_path, "pkg/helpers.py", "VALUE = 1\n")

    result = map_python_dependencies(make_workspace(tmp_path))

    assert "-> pkg/helpers.py" in result


def test_reports_syntax_errors_without_stopping_scan(
    tmp_path: Path,
) -> None:
    write_file(tmp_path, "broken.py", "def broken(:\n")
    write_file(tmp_path, "valid.py", "import json\n")

    result = map_python_dependencies(make_workspace(tmp_path))

    assert "Syntax errors:" in result
    assert "broken.py:" in result
    assert "valid.py" in result
    assert "  - json" in result


def test_skips_symlinked_python_files(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside_dependency.py"
    outside.write_text("import requests\n", encoding="utf-8")

    link = tmp_path / "linked.py"

    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are not supported in this environment.")

    write_file(tmp_path, "main.py", "import json\n")

    result = map_python_dependencies(make_workspace(tmp_path))

    assert "linked.py" not in result
    assert "outside_dependency.py" not in result
    assert "  - json" in result


def test_scan_can_be_limited_to_a_subdirectory(tmp_path: Path) -> None:
    write_file(tmp_path, "project/main.py", "import json\n")
    write_file(tmp_path, "other/extra.py", "import requests\n")

    result = map_python_dependencies(
        make_workspace(tmp_path),
        relative_path="project",
    )

    assert "project/main.py" in result
    assert "other/extra.py" not in result
    assert "  - json" in result
    assert "  - requests" not in result


def test_max_depth_limits_nested_directories(tmp_path: Path) -> None:
    write_file(tmp_path, "root.py", "import json\n")
    write_file(tmp_path, "one/two/deep.py", "import requests\n")

    result = map_python_dependencies(
        make_workspace(tmp_path),
        max_depth=1,
    )

    assert "root.py" in result
    assert "deep.py" not in result
    assert "  - requests" not in result


def test_entry_limit_reports_truncation(tmp_path: Path) -> None:
    write_file(tmp_path, "one.py", "import json\n")
    write_file(tmp_path, "two.py", "import requests\n")
    write_file(tmp_path, "three.py", "import yaml\n")

    result = map_python_dependencies(
        make_workspace(tmp_path),
        max_entries=1,
    )

    assert "Scan truncated by a safety limit: yes" in result


@pytest.mark.parametrize(
    ("max_depth", "max_entries"),
    [
        (0, 10),
        (13, 10),
        (1, 0),
        (1, 1001),
        (True, 10),
        (1, False),
    ],
)
def test_rejects_invalid_limits(
    tmp_path: Path,
    max_depth: int,
    max_entries: int,
) -> None:
    with pytest.raises(WorkspaceError):
        map_python_dependencies(
            make_workspace(tmp_path),
            max_depth=max_depth,
            max_entries=max_entries,
        )


def test_rejects_missing_scan_directory(tmp_path: Path) -> None:
    with pytest.raises(WorkspaceError):
        map_python_dependencies(
            make_workspace(tmp_path),
            relative_path="missing",
        )


def test_rejects_path_traversal(tmp_path: Path) -> None:
    with pytest.raises(WorkspaceError):
        map_python_dependencies(
            make_workspace(tmp_path),
            relative_path="../outside",
        )


def test_scan_does_not_modify_workspace_files(tmp_path: Path) -> None:
    source = write_file(
        tmp_path,
        "main.py",
        "import json\n",
    )
    original = source.read_bytes()

    map_python_dependencies(make_workspace(tmp_path))

    assert source.read_bytes() == original


def test_tool_uses_read_file_action_and_expected_name(
    tmp_path: Path,
) -> None:
    tool = create_workspace_python_dependencies_tool(
        make_workspace(tmp_path)
    )

    assert tool.name == "map_python_dependencies"
    assert tool.kind is ActionKind.READ_FILE
    assert "max_depth" in tool.parameters["properties"]
    assert "max_entries" in tool.parameters["properties"]


def test_tool_runs_dependency_scan(tmp_path: Path) -> None:
    write_file(tmp_path, "main.py", "import json\n")

    tool = create_workspace_python_dependencies_tool(
        make_workspace(tmp_path)
    )

    result = tool.run({})

    assert "Python Dependency Map" in result
    assert "  - json" in result


def test_registers_tool_once(tmp_path: Path) -> None:
    registry = ToolRegistry()
    workspace = make_workspace(tmp_path)

    registered = register_workspace_python_dependencies_tool(
        registry,
        workspace,
    )

    assert registered.name == "map_python_dependencies"
    assert registered.name in registry.names()
    assert len(registry) == 1


def test_registration_rejects_duplicate_tool(tmp_path: Path) -> None:
    registry = ToolRegistry()
    workspace = make_workspace(tmp_path)

    register_workspace_python_dependencies_tool(registry, workspace)

    with pytest.raises(ValueError, match="map_python_dependencies"):
        register_workspace_python_dependencies_tool(registry, workspace)

    assert len(registry) == 1
