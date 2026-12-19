"""Demonstrate read-only workspace metadata inspection."""

from pathlib import Path
from tempfile import TemporaryDirectory

from welvoxdive.engine import Agent
from welvoxdive.filesystem import Workspace
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_inspection import (
    register_workspace_inspection_tool,
)


def main() -> None:
    with TemporaryDirectory(prefix="welvoxdive-inspect-") as folder:
        root = Path(folder)
        (root / "src").mkdir()
        (root / "src" / "app.py").write_text(
            "print('Hello WelvoxDive')\n",
            encoding="utf-8",
        )

        workspace = Workspace(root)
        registry = ToolRegistry()
        register_workspace_inspection_tool(registry, workspace)

        provider = MockProvider([
            ToolCall(
                "inspect_workspace_path",
                {"path": "src/app.py"},
                reason="Inspect the source file metadata",
            ),
            FinalAnswer("File inspection completed."),
        ])

        agent = Agent(
            provider,
            registry,
            PermissionPolicy(PermissionLevel.TRUSTED),
        )

        result = agent.run("Inspect src/app.py without reading its contents.")

        print("Result:", result.message)
        print("State:", result.state.value)

        for step in result.steps:
            print(step.output)


if __name__ == "__main__":
    main()
