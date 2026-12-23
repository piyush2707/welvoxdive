
from welvoxdive.action_log import ActionLog
from welvoxdive.engine import Agent, RunState
from welvoxdive.filesystem import Workspace, create_workspace_tools
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import (
    FallbackProvider,
    FinalAnswer,
    MockProvider,
    Provider,
    ProviderError,
    ToolCall,
)
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_verification import WorkspaceVerifier


class UnavailableProvider(Provider):
    def next_step(self, goal, tools, history):
        raise ProviderError(
            "Primary provider unavailable",
            retryable=True,
        )


def test_agent_core_end_to_end_with_fallback_verification_and_history(
    tmp_path,
):
    workspace = Workspace(tmp_path)

    registry = ToolRegistry()
    for tool in create_workspace_tools(workspace):
        registry.register(tool)

    primary = UnavailableProvider()

    backup = MockProvider([
        ToolCall(
            "write_workspace_file",
            {
                "path": "reports/final.txt",
                "content": "WelvoxDive integration verified.",
            },
        ),
        FinalAnswer("The report was created and verified."),
    ])

    provider = FallbackProvider([primary, backup])

    agent = Agent(
        provider,
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=lambda action: True,
        verifier=WorkspaceVerifier(workspace),
    )

    result = agent.run("Create and verify the final report.")

    assert result.state is RunState.COMPLETED
    assert result.message == "The report was created and verified."
    assert result.verification is not None
    assert result.verification.verified

    assert (
        workspace.read_text("reports/final.txt")
        == "WelvoxDive integration verified."
    )

    assert len(backup.calls) == 2
    assert backup.calls[1].history[0].outcome.value == "done"

    log = ActionLog(tmp_path / "history.jsonl")
    saved = log.append(result)

    assert saved.state == RunState.COMPLETED.value
    assert len(saved.steps) == 1
    assert saved.steps[0].tool == "write_workspace_file"

    history = log.read()

    assert len(history) == 1
    assert history[0].state == RunState.COMPLETED.value
    assert history[0].steps[0].outcome == "done"
