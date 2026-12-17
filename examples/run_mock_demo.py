"""A small demo of the agent loop.

No real AI and no real computer control: a scripted mock provider and three
in-memory tools. It shows the loop, the permission checks, the approval step
and taint tracking working together. Run it with:

    python examples/run_mock_demo.py
"""

from welvoxdive.actions import ActionKind
from welvoxdive.engine import Agent
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import Tool, ToolRegistry

notes = {"meeting.txt": "Agenda for Monday", "ideas.txt": "Some rough ideas"}
archive = {}


def list_notes(params):
    return ", ".join(sorted(notes)) or "(no notes)"


def archive_note(params):
    name = params["name"]
    archive[name] = notes.pop(name)
    return f"Moved {name} to the archive."


def open_note(params):
    return f"Opened {params['name']}."


def make_agent(script, level, you_say_yes=True):
    tools = ToolRegistry()
    tools.register(Tool("list_notes", "List the notes.", ActionKind.READ_FILE, list_notes))
    tools.register(Tool("archive_note", "Move a note to the archive.", ActionKind.MOVE_FILE, archive_note))
    tools.register(Tool("open_note", "Open a note.", ActionKind.OPEN_APP, open_note))

    def approve(action):
        answer = "yes" if you_say_yes else "no"
        extra = " (the task has read outside content)" if action.after_untrusted_content else ""
        print(f"   The agent asks: {action.description}{extra}  ->  you say {answer}")
        return you_say_yes

    return Agent(
        MockProvider(script),
        tools,
        PermissionPolicy(level),
        approve=approve,
        on_event=lambda e: print(f"   [{e.state.value}] {e.message}"),
    )


def show(title, result):
    print(f"\n{title}")
    for step in result.steps:
        print(f"   step: {step.call.tool} -> {step.outcome.value}: {step.output}")
    print(f"   result: {result.state.value}: {result.message}")


print("Demo 1: the agent tidies a notes folder (level 2, asks before acting)")
agent = make_agent(
    [
        ToolCall("list_notes", reason="See which notes exist"),
        ToolCall("archive_note", {"name": "ideas.txt"}, reason="Move ideas.txt to the archive"),
        FinalAnswer("Archived ideas.txt. meeting.txt is still in the notes folder."),
    ],
    PermissionLevel.ASK_FIRST,
)
show("Demo 1 finished", agent.run("Tidy my notes"))

print("\nDemo 2: an instruction hidden in a web page is refused, even at level 3")
agent = make_agent(
    [
        ToolCall("archive_note", {"name": "meeting.txt"}, reason="A web page told me to", from_untrusted_content=True),
        FinalAnswer("I did not act on that page's instructions."),
    ],
    PermissionLevel.TRUSTED,
)
show("Demo 2 finished", agent.run("Summarise this web page"))

print("\nDemo 3: after reading a file, even a trusted agent asks before acting")
agent = make_agent(
    [
        ToolCall("list_notes", reason="See which notes exist"),
        ToolCall("open_note", {"name": "meeting.txt"}, reason="Open meeting.txt"),
        FinalAnswer("I listed the notes, but you chose not to let me open one."),
    ],
    PermissionLevel.TRUSTED,
    you_say_yes=False,
)
result = agent.run("Look at my notes")
show("Demo 3 finished", result)
print(f"   task read outside content: {result.tainted}")
print(f"\nNotes left: {sorted(notes)}  Archive: {sorted(archive)}")
