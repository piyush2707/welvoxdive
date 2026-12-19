"""Run workspace file operations through the WelvoxDive agent engine."""

from pathlib import Path
from tempfile import TemporaryDirectory

from welvoxdive.engine import Agent
from welvoxdive.filesystem import Workspace, register_workspace_tools
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry


def main() -> None:
    with TemporaryDirectory(prefix="welvoxdive-") as folder:
        workspace = Workspace(Path(folder))

        registry = ToolRegistry()
        register_workspace_tools(registry, workspace)

        provider = MockProvider([
            ToolCall(
                "write_workspace_file",
                {
                    "path": "demo/hello.txt",
                    "content": "Hello from WelvoxDive!",
                },
                reason="Create a demo file",
            ),
            ToolCall(
                "read_workspace_file",
                {"path": "demo/hello.txt"},
                reason="Read the demo file",
            ),
            FinalAnswer("Workspace demonstration completed."),
        ])

        policy = PermissionPolicy(PermissionLevel.TRUSTED)

        agent = Agent(
            provider,
            registry,
            policy,
            approve=lambda action: (
                print(f"Approval requested: {action.description}") or True
            ),
        )

        result = agent.run("Create and read demo/hello.txt")

        print("\nResult:", result.message)
        print("State:", result.state.value)

        for step in result.steps:
            print(f"{step.call.tool}: {step.outcome.value} — {step.output}")


if __name__ == "__main__":
    main()
