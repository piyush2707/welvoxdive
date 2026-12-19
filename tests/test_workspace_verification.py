
from welvoxdive.engine import Agent, RunState
from welvoxdive.filesystem import Workspace, register_workspace_tools
from welvoxdive.permissions import PermissionLevel, PermissionPolicy
from welvoxdive.providers import FinalAnswer, MockProvider, ToolCall
from welvoxdive.tools import ToolRegistry
from welvoxdive.workspace_verification import WorkspaceVerifier


def build_agent(workspace, script, approve=None):
    registry = ToolRegistry()
    register_workspace_tools(registry, workspace)

    return Agent(
        MockProvider(script),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=approve,
        verifier=WorkspaceVerifier(workspace),
    )


def test_write_is_verified_from_disk(tmp_path):
    workspace = Workspace(tmp_path)

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "write_workspace_file",
                {"path": "report.txt", "content": "Verified report"},
            ),
            FinalAnswer("Report saved."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Save a report.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert workspace.read_text("report.txt") == "Verified report"


def test_write_fails_verification_if_content_differs(tmp_path):
    workspace = Workspace(tmp_path)

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "write_workspace_file",
                {"path": "report.txt", "content": "Expected content"},
            ),
            FinalAnswer("Report saved."),
        ],
        approve=lambda action: True,
    )

    # Simulate a tool that reports success but writes different content.
    original = workspace.write_text

    def incorrect_write(path, content):
        original(path, "Different content")
        return "Write succeeded"

    workspace.write_text = incorrect_write

    result = agent.run("Save the expected report.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert result.verification.failed_tools


def test_delete_is_verified_from_disk(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "remove.txt").write_text("remove me")

    agent = build_agent(
        workspace,
        [
            ToolCall("delete_workspace_file", {"path": "remove.txt"}),
            FinalAnswer("Deleted."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Delete the file.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert not (tmp_path / "remove.txt").exists()


def test_delete_fails_if_file_remains(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "keep.txt").write_text("keep me")

    agent = build_agent(
        workspace,
        [
            ToolCall("delete_workspace_file", {"path": "keep.txt"}),
            FinalAnswer("Deleted."),
        ],
        approve=lambda action: True,
    )

    # Simulate a tool that claims deletion without changing the file.
    from welvoxdive.filesystem import create_workspace_tools

    registry = ToolRegistry()
    tools = create_workspace_tools(workspace)

    for tool in tools:
        if tool.name == "delete_workspace_file":
            from welvoxdive.tools import Tool
            registry.register(Tool(
                name=tool.name,
                description=tool.description,
                kind=tool.kind,
                run=lambda params: "Deleted successfully",
                parameters=tool.parameters,
            ))
        else:
            registry.register(tool)

    agent = Agent(
        MockProvider([
            ToolCall("delete_workspace_file", {"path": "keep.txt"}),
            FinalAnswer("Deleted."),
        ]),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=lambda action: True,
        verifier=WorkspaceVerifier(workspace),
    )

    result = agent.run("Delete the file.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert (tmp_path / "keep.txt").exists()


def test_move_is_verified_from_disk(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "before.txt").write_text("move me")

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "move_workspace_file",
                {"source": "before.txt", "destination": "after.txt"},
            ),
            FinalAnswer("Moved."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Move the file.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert not (tmp_path / "before.txt").exists()
    assert workspace.read_text("after.txt") == "move me"


def test_declined_mutation_fails_verification(tmp_path):
    workspace = Workspace(tmp_path)

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "write_workspace_file",
                {"path": "blocked.txt", "content": "not written"},
            ),
            FinalAnswer("Finished."),
        ],
        approve=lambda action: False,
    )

    result = agent.run("Write a file.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert not (tmp_path / "blocked.txt").exists()


def test_read_only_task_needs_no_mutation_verification(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("hello")

    agent = build_agent(
        workspace,
        [
            ToolCall("read_workspace_file", {"path": "notes.txt"}),
            FinalAnswer("Read complete."),
        ],
    )

    result = agent.run("Read notes.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert result.verification.required_tools == ()

def test_write_then_move_is_verified_as_one_sequence(tmp_path):
    workspace = Workspace(tmp_path)

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "write_workspace_file",
                {"path": "draft.txt", "content": "final report"},
            ),
            ToolCall(
                "move_workspace_file",
                {"source": "draft.txt", "destination": "reports/final.txt"},
            ),
            FinalAnswer("Report created and moved."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Create a report and move it into reports.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert not (tmp_path / "draft.txt").exists()
    assert workspace.read_text("reports/final.txt") == "final report"


def test_move_verification_detects_changed_destination_content(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "source.txt").write_text("original content")

    original_move = workspace.move_file

    def altered_move(source, destination):
        result = original_move(source, destination)
        workspace.write_text(destination, "changed content")
        return result

    workspace.move_file = altered_move

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "move_workspace_file",
                {"source": "source.txt", "destination": "target.txt"},
            ),
            FinalAnswer("Move complete."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Move source.txt to target.txt.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert "final-state:target.txt" in result.verification.failed_tools


def test_copy_is_verified_from_disk(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "original.txt").write_text("important data")

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "copy_workspace_file",
                {"source": "original.txt", "destination": "backup.txt"},
            ),
            FinalAnswer("Copy complete."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Copy the original file.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert workspace.read_text("original.txt") == "important data"
    assert workspace.read_text("backup.txt") == "important data"


def test_copy_verification_detects_changed_destination(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "original.txt").write_text("original data")

    original_copy = workspace.copy_file

    def altered_copy(source, destination):
        result = original_copy(source, destination)
        workspace.write_text(destination, "changed data")
        return result

    workspace.copy_file = altered_copy

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "copy_workspace_file",
                {"source": "original.txt", "destination": "backup.txt"},
            ),
            FinalAnswer("Copy complete."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Copy the original file.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert "final-state:backup.txt" in result.verification.failed_tools


def test_copy_requires_approval(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "original.txt").write_text("keep me")

    asked = []

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "copy_workspace_file",
                {"source": "original.txt", "destination": "backup.txt"},
            ),
            FinalAnswer("Copy complete."),
        ],
        approve=lambda action: asked.append(action) or True,
    )

    result = agent.run("Copy the original file.")

    assert result.state is RunState.COMPLETED
    assert len(asked) == 1
    assert asked[0].kind.value == "copy_file"


def test_declined_copy_preserves_source_and_destination(tmp_path):
    workspace = Workspace(tmp_path)
    (tmp_path / "original.txt").write_text("keep me")

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "copy_workspace_file",
                {"source": "original.txt", "destination": "backup.txt"},
            ),
            FinalAnswer("Copy declined."),
        ],
        approve=lambda action: False,
    )

    result = agent.run("Copy the original file.")

    assert result.state is RunState.ERROR
    assert workspace.read_text("original.txt") == "keep me"
    assert not (tmp_path / "backup.txt").exists()


def test_directory_creation_is_verified_from_disk(tmp_path):
    workspace = Workspace(tmp_path)

    agent = build_agent(
        workspace,
        [
            ToolCall(
                "create_workspace_directory",
                {"path": "projects/demo"},
            ),
            FinalAnswer("Directory created."),
        ],
        approve=lambda action: True,
    )

    result = agent.run("Create projects/demo.")

    assert result.state is RunState.COMPLETED
    assert result.verification.verified
    assert (tmp_path / "projects" / "demo").is_dir()


def test_directory_creation_fails_verification_if_missing(tmp_path):
    workspace = Workspace(tmp_path)

    from welvoxdive.filesystem import create_workspace_tools
    from welvoxdive.tools import Tool

    registry = ToolRegistry()

    for tool in create_workspace_tools(workspace):
        if tool.name == "create_workspace_directory":
            registry.register(
                Tool(
                    name=tool.name,
                    description=tool.description,
                    kind=tool.kind,
                    run=lambda params: "Directory created.",
                    parameters=tool.parameters,
                )
            )
        else:
            registry.register(tool)

    agent = Agent(
        MockProvider([
            ToolCall(
                "create_workspace_directory",
                {"path": "projects/demo"},
            ),
            FinalAnswer("Directory created."),
        ]),
        registry,
        PermissionPolicy(PermissionLevel.TRUSTED),
        approve=lambda action: True,
        verifier=WorkspaceVerifier(workspace),
    )

    result = agent.run("Create projects/demo.")

    assert result.state is RunState.ERROR
    assert not result.verification.verified
    assert "final-directory:projects/demo" in result.verification.failed_tools


