"""Demonstrate independent read-back verification using in-memory state.

This example simulates a file. It does not access the real filesystem.
"""

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import Tool, ToolRegistry
from welvoxdive.verification import (
    EvidenceCheck,
    IndependentEvidenceVerifier,
)


def main() -> None:
    simulated_disk = {}

    def save_report(params):
        simulated_disk[params["filename"]] = "Quarterly report"
        return "Save operation requested."

    def read_report_back():
        return simulated_disk.get("report.txt", "")

    registry = ToolRegistry()
    registry.register(
        Tool(
            "save_report",
            "Save a report.",
            ActionKind.CLICK,
            save_report,
        )
    )

    provider = MockProvider([
        ToolCall(
            "save_report",
            {"filename": "report.txt"},
            reason="Save the report.",
        ),
        FinalAnswer("The report is saved."),
    ])

    verifier = IndependentEvidenceVerifier({
        "save_report": EvidenceCheck(
            expected="Quarterly report",
            inspect=read_report_back,
        )
    })

    agent = Agent(
        provider,
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        verifier=verifier,
    )

    result = agent.run("Save the quarterly report.")

    print("State:", result.state.value)
    print("Message:", result.message)
    print("Verified:", result.verification.verified)
    print("Evidence:", result.verification.completed_tools)


if __name__ == "__main__":
    main()
