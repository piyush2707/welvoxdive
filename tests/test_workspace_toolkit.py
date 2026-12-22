
"""Tests for unified workspace tool creation and registration."""

import pytest

from welvoxdive.filesystem import Workspace
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_toolkit import (
    create_workspace_toolkit,
    register_workspace_toolkit,
)


EXPECTED_TOOL_NAMES = {
    "read_workspace_file",
    "write_workspace_file",
    "list_workspace_directory",
    "create_workspace_directory",
    "delete_workspace_file",
    "copy_workspace_file",
    "move_workspace_file",
    "inspect_workspace_path",
    "search_workspace_files",
}


def test_create_workspace_toolkit_returns_all_tools(tmp_path):
    workspace = Workspace(tmp_path)

    tools = create_workspace_toolkit(workspace)

    assert isinstance(tools, tuple)
    assert {tool.name for tool in tools} == EXPECTED_TOOL_NAMES
    assert len(tools) == 9


def test_workspace_toolkit_names_are_unique(tmp_path):
    workspace = Workspace(tmp_path)

    tools = create_workspace_toolkit(workspace)
    names = [tool.name for tool in tools]

    assert len(names) == len(set(names))


def test_create_workspace_toolkit_does_not_modify_registry(tmp_path):
    workspace = Workspace(tmp_path)
    registry = ToolRegistry()

    create_workspace_toolkit(workspace)

    assert len(registry) == 0


def test_register_workspace_toolkit_registers_every_tool(tmp_path):
    workspace = Workspace(tmp_path)
    registry = ToolRegistry()

    tools = register_workspace_toolkit(registry, workspace)

    assert isinstance(tools, tuple)
    assert {tool.name for tool in tools} == EXPECTED_TOOL_NAMES
    assert set(registry.names()) == EXPECTED_TOOL_NAMES
    assert len(registry) == 9

    for tool in tools:
        assert registry.get(tool.name) is tool


def test_registration_conflict_does_not_partially_register(tmp_path):
    workspace = Workspace(tmp_path)
    registry = ToolRegistry()

    existing_tool = create_workspace_toolkit(workspace)[0]
    registry.register(existing_tool)

    original_names = registry.names()

    with pytest.raises(ValueError, match="Workspace toolkit name conflict"):
        register_workspace_toolkit(registry, workspace)

    assert registry.names() == original_names
    assert len(registry) == 1


def test_create_workspace_toolkit_rejects_invalid_workspace():
    with pytest.raises(TypeError, match="workspace must be a Workspace"):
        create_workspace_toolkit(object())


def test_register_workspace_toolkit_rejects_invalid_registry(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(TypeError, match="registry must be a ToolRegistry"):
        register_workspace_toolkit(object(), workspace)


def test_register_workspace_toolkit_rejects_invalid_workspace():
    registry = ToolRegistry()

    with pytest.raises(TypeError, match="workspace must be a Workspace"):
        register_workspace_toolkit(registry, object())

    assert len(registry) == 0
