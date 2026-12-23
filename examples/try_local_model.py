
"""Try WelvoxDive with a local AI model.

Requires a running OpenAI-compatible local model server.
Default endpoint: http://localhost:11434/v1

Example model: llama3.2

The example uses in-memory notes only. It does not modify real files.
"""

from __future__ import annotations

import os
import sys

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent, RunState
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import LocalModelProvider
from welvoxdive.tools import Tool, ToolRegistry

DEFAULT_BASE_URL = "http://localhost:11434/v1"
GOAL = "Read my notes and give me a short summary."

NOTES = {
    "ideas.txt": "Build a useful AI assistant.",
    "todo.txt": "Review the project roadmap.",
    "plans.txt": "Test WelvoxDive with a local model.",
}


def build_tools() -> ToolRegistry:
    registry = ToolRegistry()

    def list_notes(params):
        return ", ".join(sorted(NOTES))

    def read_note(params):
        name = str(params.get("name", ""))
        if name not in NOTES:
            return f"No note called {name}."
        return NOTES[name]

    registry.register(
        Tool(
            "list_notes",
            "List the available note names.",
            ActionKind.READ_FILE,
            list_notes,
        )
    )

    registry.register(
        Tool(
            "read_note",
            "Read one in-memory note by name.",
            ActionKind.READ_FILE,
            read_note,
            {
                "type": "object",
                "properties": {
                    "name": {"type": "string"}
                },
                "required": ["name"],
            },
        )
    )

    return registry


def main(environ=None) -> int:
    env = os.environ if environ is None else environ

    model = (env.get("WELVOXDIVE_MODEL") or "llama3.2").strip()
    base_url = (
        env.get("WELVOXDIVE_BASE_URL") or DEFAULT_BASE_URL
    ).strip()

    try:
        provider = LocalModelProvider(
            base_url=base_url,
            model=model,
            timeout=90,
        )
    except ValueError as exc:
        print(f"Setup problem: {exc}")
        return 3

    agent = Agent(
        provider,
        build_tools(),
        PermissionPolicy(PermissionLevel.TRUSTED),
        max_steps=8,
    )

    print("WelvoxDive local model check")
    print(f"Model: {model}")
    print(f"Endpoint: {base_url}")
    print(f"Task: {GOAL}\n")

    result = agent.run(GOAL)

    print("\nResult:", result.state.value)
    print("Message:", result.message)

    print("\nSteps:")
    for number, step in enumerate(result.steps, start=1):
        print(
            f"{number}. {step.call.tool} "
            f"-> {step.outcome.value}"
        )

    if result.state is RunState.COMPLETED:
        print("\nLocal model test completed.")
        return 0

    print("\nLocal model test did not complete.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
