from welvoxdive.engine import Agent, RunState
from welvoxdive.filesystem import Workspace, register_workspace_tools
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry


def build_agent(workspace, script, approve=None):
    registry = ToolRegistry()
    register_workspace_tools(registry, workspace)

    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    agent = Agent(
        MockProvider(script),
        registry,
        policy,
        approve=approve,
    )

    return agent, policy


def test_agent_reads_file_through_workspace_tool(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("Workspace data", encoding="utf-8")

    agent, policy = build_agent(
        workspace,
        [
            ToolCall("read_workspace_file", {"path": "notes.txt"}),
            FinalAnswer("Read completed."),
        ],
    )

    result = agent.run("Read notes.txt")

    assert result.state is RunState.COMPLETED
    assert result.steps[0].output == "Workspace data"
    assert policy.audit[0].kind.value == "read_file"


def test_agent_write_requires_user_approval(tmp_path):
    workspace = Workspace(tmp_path)
    asked = []

    agent, policy = build_agent(
        workspace,
        [
            ToolCall(
                "write_workspace_file",
                {"path": "new.txt", "content": "Created by agent"},
            ),
            FinalAnswer("Finished."),
        ],
        approve=lambda action: asked.append(action) or True,
    )

    result = agent.run("Create new.txt")

    assert result.state is RunState.COMPLETED
    assert len(asked) == 1
    assert asked[0].kind.value == "write_file"
    assert (tmp_path / "new.txt").read_text() == "Created by agent"
    assert policy.audit[0].decision.value == "ask"


def test_declined_write_never_changes_workspace(tmp_path):
    workspace = Workspace(tmp_path)

    agent, _ = build_agent(
        workspace,
        [
            ToolCall(
                "write_workspace_file",
                {"path": "blocked.txt", "content": "Should not exist"},
            ),
            FinalAnswer("The write was declined."),
        ],
        approve=lambda action: False,
    )

    result = agent.run("Create blocked.txt")

    assert result.state is RunState.COMPLETED
    assert not (tmp_path / "blocked.txt").exists()
    assert result.steps[0].outcome.value == "declined"


def test_chat_only_agent_cannot_read_workspace(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "secret.txt").write_text("Private data")

    registry = ToolRegistry()
    register_workspace_tools(registry, workspace)

    agent = Agent(
        MockProvider([
            ToolCall("read_workspace_file", {"path": "secret.txt"}),
            FinalAnswer("No file access."),
        ]),
        registry,
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = agent.run("Read secret.txt")

    assert result.state is RunState.COMPLETED
    assert result.steps[0].outcome.value == "denied"
    assert result.steps[0].output != "Private data"
