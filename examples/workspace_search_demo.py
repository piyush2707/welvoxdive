
"""Demonstrate read-only workspace content search."""

from pathlib import Path
from tempfile import TemporaryDirectory

from welvoxdive.filesystem import Workspace
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry
from welvoxdive.engine import Agent
from welvoxdive.workspace_search import register_workspace_search_tool


def main() -> None:
    with TemporaryDirectory(prefix="welvoxdive-search-") as folder:
        root = Path(folder)
        (root / "src").mkdir()
        (root / "src" / "app.py").write_text(
            "def main():\n    print('Hello WelvoxDive')\n",
            encoding="utf-8",
        )

        workspace = Workspace(root)
        registry = ToolRegistry()
        register_workspace_search_tool(registry, workspace)

        provider = MockProvider([
            ToolCall(
                "search_workspace_files",
                {"query": "WelvoxDive"},
                reason="Find the project reference",
            ),
            FinalAnswer("Search finished."),
        ])

        agent = Agent(
            provider,
            registry,
            PermissionPolicy(PermissionLevel.TRUSTED),
        )

        result = agent.run("Find references to WelvoxDive.")

        print("Result:", result.message)
        print("State:", result.state.value)

        for step in result.steps:
            print(step.output)


if __name__ == "__main__":
    main()
