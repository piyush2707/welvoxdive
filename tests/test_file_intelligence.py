
import pytest

from welvoxdive.file_intelligence import (
    FileIntelligenceAdapter,
    FileIntelligenceManager,
    FileOperation,
    FileResult,
)
from welvoxdive.filesystem import Workspace, WorkspaceError
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


@pytest.fixture
def file_setup(tmp_path):
    workspace = Workspace(tmp_path)
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    manager = FileIntelligenceManager(workspace, policy)
    adapter = FileIntelligenceAdapter(manager, workspace)

    return workspace, policy, manager, adapter


def test_manager_requires_workspace_and_policy():
    with pytest.raises(TypeError):
        FileIntelligenceManager(
            "invalid",
            PermissionPolicy(),
        )

    with pytest.raises(TypeError):
        FileIntelligenceManager(
            Workspace,
            "invalid",
        )


def test_adapter_requires_valid_dependencies(tmp_path):
    workspace = Workspace(tmp_path)

    with pytest.raises(TypeError):
        FileIntelligenceAdapter("invalid", workspace)

    with pytest.raises(TypeError):
        FileIntelligenceAdapter(
            FileIntelligenceManager(
                workspace,
                PermissionPolicy(),
            ),
            "invalid",
        )


def test_adapter_requires_same_workspace(tmp_path):
    first_root = tmp_path / "first"
    second_root = tmp_path / "second"
    first_root.mkdir()
    second_root.mkdir()

    first = Workspace(first_root)
    second = Workspace(second_root)

    manager = FileIntelligenceManager(
        first,
        PermissionPolicy(PermissionLevel.TRUSTED),
    )

    with pytest.raises(ValueError):
        FileIntelligenceAdapter(manager, second)


def test_trusted_level_allows_file_read(file_setup):
    workspace, _, manager, adapter = file_setup
    (workspace.root / "notes.txt").write_text("Hello WelvoxDive")

    result = manager.request_read("notes.txt")

    assert result.decision is Decision.ALLOW
    assert result.approved
    assert adapter.execute(result) == "Hello WelvoxDive"


def test_trusted_level_allows_directory_inspection(file_setup):
    workspace, _, manager, adapter = file_setup
    (workspace.root / "notes.txt").write_text("Hello")
    (workspace.root / "documents").mkdir()

    result = manager.request_list_directory(".")

    assert result.decision is Decision.ALLOW

    output = adapter.execute(result)

    assert "file: notes.txt" in output
    assert "directory: documents" in output


def test_directory_inspection_supports_subdirectories(file_setup):
    workspace, _, manager, adapter = file_setup
    folder = workspace.root / "documents"
    folder.mkdir()
    (folder / "report.txt").write_text("Report")

    result = manager.request_list_directory("documents")

    assert "file: report.txt" in adapter.execute(result)


def test_ask_first_requires_explicit_approval(tmp_path):
    workspace = Workspace(tmp_path)
    (workspace.root / "notes.txt").write_text("Secret notes")

    policy = PermissionPolicy(PermissionLevel.ASK_FIRST)
    manager = FileIntelligenceManager(workspace, policy)
    adapter = FileIntelligenceAdapter(manager, workspace)

    pending = manager.request_read("notes.txt")

    assert pending.decision is Decision.ASK
    assert not pending.approved

    approved = manager.approve(pending.authorization_token)

    assert approved.decision is Decision.ALLOW
    assert approved.approved
    assert adapter.execute(approved) == "Secret notes"


def test_rejected_request_cannot_read_file(tmp_path):
    workspace = Workspace(tmp_path)
    (workspace.root / "notes.txt").write_text("Secret")

    manager = FileIntelligenceManager(
        workspace,
        PermissionPolicy(PermissionLevel.ASK_FIRST),
    )
    adapter = FileIntelligenceAdapter(manager, workspace)

    pending = manager.request_read("notes.txt")
    rejected = manager.reject(pending.authorization_token)

    assert rejected.decision is Decision.DENY

    with pytest.raises(PermissionError):
        adapter.execute(rejected)


def test_chat_only_denies_file_access(file_setup):
    workspace, policy, manager, adapter = file_setup
    (workspace.root / "notes.txt").write_text("Secret")

    policy.set_level(PermissionLevel.CHAT_ONLY)
    result = manager.request_read("notes.txt")

    assert result.decision is Decision.DENY
    assert not result.approved

    with pytest.raises(PermissionError):
        adapter.execute(result)


def test_observe_level_denies_file_access(file_setup):
    workspace, policy, manager, _ = file_setup
    (workspace.root / "notes.txt").write_text("Secret")

    policy.set_level(PermissionLevel.OBSERVE)
    result = manager.request_read("notes.txt")

    assert result.decision is Decision.DENY


def test_emergency_stop_blocks_new_file_requests(file_setup):
    workspace, policy, manager, _ = file_setup
    (workspace.root / "notes.txt").write_text("Secret")

    policy.emergency_stop()
    result = manager.request_read("notes.txt")

    assert result.decision is Decision.DENY


def test_emergency_stop_blocks_existing_authorization(file_setup):
    workspace, policy, manager, adapter = file_setup
    (workspace.root / "notes.txt").write_text("Secret")

    result = manager.request_read("notes.txt")
    policy.emergency_stop()

    with pytest.raises(PermissionError):
        adapter.execute(result)


def test_emergency_stop_blocks_pending_approval(file_setup):
    workspace, policy, manager, _ = file_setup
    (workspace.root / "notes.txt").write_text("Secret")

    policy.set_level(PermissionLevel.ASK_FIRST)
    pending = manager.request_read("notes.txt")

    policy.emergency_stop()
    result = manager.approve(pending.authorization_token)

    assert result.decision is Decision.DENY
    assert not result.approved


def test_authorization_can_only_be_used_once(file_setup):
    workspace, _, manager, adapter = file_setup
    (workspace.root / "notes.txt").write_text("Hello")

    result = manager.request_read("notes.txt")

    assert adapter.execute(result) == "Hello"

    with pytest.raises(PermissionError):
        adapter.execute(result)


def test_authorization_cannot_be_used_for_another_path(file_setup):
    workspace, _, manager, adapter = file_setup
    (workspace.root / "first.txt").write_text("First")

    result = manager.request_read("first.txt")

    forged = FileResult(
        decision=Decision.ALLOW,
        operation=FileOperation.READ_TEXT,
        path="second.txt",
        reason="Fake approval",
        authorization_token=result.authorization_token,
    )

    with pytest.raises(PermissionError):
        adapter.execute(forged)


def test_authorization_cannot_be_used_for_another_operation(file_setup):
    workspace, _, manager, adapter = file_setup
    (workspace.root / "notes.txt").write_text("Hello")

    result = manager.request_read("notes.txt")

    forged = FileResult(
        decision=Decision.ALLOW,
        operation=FileOperation.LIST_DIRECTORY,
        path="notes.txt",
        reason="Fake approval",
        authorization_token=result.authorization_token,
    )

    with pytest.raises(PermissionError):
        adapter.execute(forged)


def test_fabricated_authorization_is_rejected(file_setup):
    _, _, _, adapter = file_setup

    forged = FileResult(
        decision=Decision.ALLOW,
        operation=FileOperation.READ_TEXT,
        path="notes.txt",
        reason="Fake approval",
        authorization_token="fake-token",
    )

    with pytest.raises(PermissionError):
        adapter.execute(forged)


def test_invalid_result_is_rejected(file_setup):
    _, _, _, adapter = file_setup

    with pytest.raises(TypeError):
        adapter.execute("approved")


@pytest.mark.parametrize(
    "path",
    [
        "",
        " ",
        "../secret.txt",
        "../../etc/passwd",
        "/etc/passwd",
    ],
)
def test_read_rejects_invalid_or_unsafe_paths(file_setup, path):
    _, _, manager, _ = file_setup

    with pytest.raises(WorkspaceError):
        manager.request_read(path)


def test_directory_listing_rejects_parent_traversal(file_setup):
    _, _, manager, _ = file_setup

    with pytest.raises(WorkspaceError):
        manager.request_list_directory("../")


def test_missing_file_fails_during_execution(file_setup):
    _, _, manager, adapter = file_setup

    result = manager.request_read("missing.txt")

    with pytest.raises(WorkspaceError):
        adapter.execute(result)


def test_binary_file_is_not_read_as_text(file_setup):
    workspace, _, manager, adapter = file_setup
    (workspace.root / "binary.dat").write_bytes(b"\xff\xfe")

    result = manager.request_read("binary.dat")

    with pytest.raises(WorkspaceError):
        adapter.execute(result)


def test_file_requests_are_recorded_in_audit_log(file_setup):
    workspace, policy, manager, _ = file_setup
    (workspace.root / "notes.txt").write_text("Hello")

    manager.request_read("notes.txt")
    manager.request_list_directory(".")

    assert len(policy.audit) == 2
    assert all(
        entry.kind.value == "read_file"
        for entry in policy.audit
    )
    assert all(
        entry.decision is Decision.ALLOW
        for entry in policy.audit
    )


def test_unknown_approval_token_is_rejected(file_setup):
    _, _, manager, _ = file_setup

    with pytest.raises(KeyError):
        manager.approve("unknown-token")


def test_unknown_rejection_token_is_rejected(file_setup):
    _, _, manager, _ = file_setup

    with pytest.raises(KeyError):
        manager.reject("unknown-token")


def test_empty_directory_can_be_inspected(file_setup):
    _, _, manager, adapter = file_setup

    result = manager.request_list_directory(".")

    assert adapter.execute(result) == "(empty directory)"
