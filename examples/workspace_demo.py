"""Demonstrate workspace operations through the WelvoxDive agent."""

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
                {"path": "demo/hello.txt", "content": "Hello WelvoxDive!"},
                reason="Create the demo file",
            ),
            ToolCall(
                "move_workspace_file",
                {
                    "source": "demo/hello.txt",
                    "destination": "demo/renamed.txt",
                },
                reason="Rename the demo file",
            ),
            ToolCall(
                "read_workspace_file",
                {"path": "demo/renamed.txt"},
                reason="Verify the renamed file",
            ),
            FinalAnswer("Workspace demo completed."),
        ])

        policy = PermissionPolicy(PermissionLevel.TRUSTED)

        def approve(action):
            print(f"\nApproval requested: {action.description}")
            return True

        agent = Agent(
            provider,
            registry,
            policy,
            approve=approve,
        )

        result = agent.run("Create, rename and read a demo file")

        print("\nResult:", result.message)
        print("State:", result.state.value)

        for step in result.steps:
            print(f"{step.call.tool}: {step.outcome.value} — {step.output}")


if __name__ == "__main__":
    main()
