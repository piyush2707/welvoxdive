
import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.applications import AppSpec, ApplicationCatalog
from welvoxdive.application_manager import (
    ApplicationManager,
    ApplicationOperation,
)
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


def make_manager(level):
    catalog = ApplicationCatalog()
    catalog.register(
        AppSpec(
            app_id="browser",
            display_name="Web Browser",
            executable="browser",
        )
    )

    permissions = PermissionPolicy(level)
    manager = ApplicationManager(catalog, permissions)

    return manager, permissions


def test_manager_rejects_invalid_catalog():
    with pytest.raises(TypeError):
        ApplicationManager("invalid", PermissionPolicy())


def test_manager_rejects_invalid_permission_policy():
    catalog = ApplicationCatalog()

    with pytest.raises(TypeError):
        ApplicationManager(catalog, "invalid")


def test_open_application_at_trusted_level_is_allowed():
    manager, _ = make_manager(PermissionLevel.TRUSTED)

    result = manager.request_open("browser")

    assert result.decision is Decision.ALLOW
    assert result.approved
    assert result.operation is ApplicationOperation.OPEN
    assert result.app_id == "browser"


def test_open_application_at_ask_first_level_requires_approval():
    manager, _ = make_manager(PermissionLevel.ASK_FIRST)

    result = manager.request_open("browser")

    assert result.decision is Decision.ASK
    assert not result.approved


def test_open_application_at_chat_only_level_is_denied():
    manager, _ = make_manager(PermissionLevel.CHAT_ONLY)

    result = manager.request_open("browser")

    assert result.decision is Decision.DENY
    assert not result.approved


@pytest.mark.parametrize(
    "level",
    [PermissionLevel.ASK_FIRST, PermissionLevel.TRUSTED],
)
def test_closing_application_always_requires_approval(level):
    manager, permissions = make_manager(level)

    result = manager.request_close("browser")

    assert result.decision is Decision.ASK
    assert not result.approved
    assert result.operation is ApplicationOperation.CLOSE
    assert permissions.audit[-1].kind is ActionKind.CLOSE_APP


def test_emergency_stop_blocks_open_request():
    manager, permissions = make_manager(PermissionLevel.TRUSTED)
    permissions.emergency_stop()

    result = manager.request_open("browser")

    assert result.decision is Decision.DENY
    assert not result.approved


def test_unknown_application_is_rejected():
    manager, _ = make_manager(PermissionLevel.TRUSTED)

    with pytest.raises(KeyError):
        manager.request_open("unknown")


def test_application_request_is_recorded_in_audit_log():
    manager, permissions = make_manager(PermissionLevel.TRUSTED)

    manager.request_open("browser")

    assert len(permissions.audit) == 1
    assert permissions.audit[0].kind is ActionKind.OPEN_APP
    assert permissions.audit[0].decision is Decision.ALLOW


def test_manager_does_not_execute_application():
    manager, _ = make_manager(PermissionLevel.TRUSTED)

    result = manager.request_open("browser")

    assert result.approved
    assert result.app_id == "browser"


def test_wrong_app_does_not_consume_authorization():
    manager, _ = make_manager(PermissionLevel.TRUSTED)

    result = manager.request_open("browser")

    with pytest.raises(PermissionError):
        manager.consume_authorization(
            authorization_token=result.authorization_token,
            app_id="editor",
            operation=ApplicationOperation.OPEN,
        )

    request = manager.consume_authorization(
        authorization_token=result.authorization_token,
        app_id="browser",
        operation=ApplicationOperation.OPEN,
    )

    assert request.app.app_id == "browser"


def test_wrong_operation_does_not_consume_authorization():
    manager, _ = make_manager(PermissionLevel.TRUSTED)

    result = manager.request_open("browser")

    with pytest.raises(PermissionError):
        manager.consume_authorization(
            authorization_token=result.authorization_token,
            app_id="browser",
            operation=ApplicationOperation.CLOSE,
        )

    request = manager.consume_authorization(
        authorization_token=result.authorization_token,
        app_id="browser",
        operation=ApplicationOperation.OPEN,
    )

    assert request.operation is ApplicationOperation.OPEN


def test_authorization_can_only_be_consumed_once():
    manager, _ = make_manager(PermissionLevel.TRUSTED)

    result = manager.request_open("browser")

    manager.consume_authorization(
        authorization_token=result.authorization_token,
        app_id="browser",
        operation=ApplicationOperation.OPEN,
    )

    with pytest.raises(PermissionError):
        manager.consume_authorization(
            authorization_token=result.authorization_token,
            app_id="browser",
            operation=ApplicationOperation.OPEN,
        )
