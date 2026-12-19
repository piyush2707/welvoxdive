"""Demonstrate checking a tool's recorded output before accepting an answer.

This is a mock example. It does not create a real file.
"""

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import Tool, ToolRegistry
from welvoxdive.verification import ExpectedOutputVerifier


def main() -> None:
    registry = ToolRegistry()

    def mock_save(params: dict) -> str:
        filename = params.get("filename", "report.txt")
        return f"Saved: {filename}"

    registry.register(
        Tool(
            name="save_report",
            description="Save a report.",
            kind=ActionKind.CLICK,
            run=mock_save,
        )
    )

    provider = MockProvider(
        [
            ToolCall(
                "save_report",
                {"filename": "report.txt"},
                reason="Save the report.",
            ),
            FinalAnswer("The report has been saved."),
        ]
    )

    verifier = ExpectedOutputVerifier(
        {"save_report": "Saved: report.txt"}
    )

    agent = Agent(
        provider,
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        verifier=verifier,
    )

    result = agent.run("Save report.txt.")

    print("State:", result.state.value)
    print("Message:", result.message)

    if result.verification is not None:
        print("Verified:", result.verification.verified)
        print("Evidence:", result.verification.completed_tools)
        print("Details:", result.verification.message)


if __name__ == "__main__":
    main()
