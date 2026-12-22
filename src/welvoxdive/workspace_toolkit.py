
"""Unified registration for WelvoxDive workspace tools."""

from __future__ import annotations

from .filesystem import (
    Workspace,
    create_workspace_tools,
)
from .tools import Tool, ToolRegistry
from .workspace_inspection import (
    create_workspace_inspection_tool,
)
from .workspace_search import (
    create_workspace_search_tool,
)


def create_workspace_toolkit(
    workspace: Workspace,
) -> tuple[Tool, ...]:
    """Create the complete set of workspace tools."""

    if not isinstance(workspace, Workspace):
        raise TypeError("workspace must be a Workspace.")

    return (
        *create_workspace_tools(workspace),
        create_workspace_inspection_tool(workspace),
        create_workspace_search_tool(workspace),
    )


def register_workspace_toolkit(
    registry: ToolRegistry,
    workspace: Workspace,
) -> tuple[Tool, ...]:
    """Register all workspace tools without partial registration."""

    if not isinstance(registry, ToolRegistry):
        raise TypeError("registry must be a ToolRegistry.")

    tools = create_workspace_toolkit(workspace)
    existing = set(registry.names())

    conflicts = [
        tool.name
        for tool in tools
        if tool.name in existing
    ]

    if conflicts:
        raise ValueError(
            "Workspace toolkit name conflict: "
            + ", ".join(conflicts)
        )

    for tool in tools:
        registry.register(tool)

    return tools
