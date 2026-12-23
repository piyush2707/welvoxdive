
import pytest

from welvoxdive.application_adapter import ApplicationAdapter
from welvoxdive.application_manager import (
    ApplicationManager,
    ApplicationOperation,
    ApplicationResult,
)
from welvoxdive.applications import AppSpec, ApplicationCatalog
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


class FakeApplicationAdapter(ApplicationAdapter):
    """Test adapter that records operations without touching the OS."""

    def __init__(self, manager):
        super().__init__(manager)
        self.launched = []
        self.closed = []

    def launch(self, app):
        self.launched.append(app.app_id)

    def close(self, app):
        self.closed.append(app.app_id)


def make_setup(level=PermissionLevel.TRUSTED):
    app = AppSpec(
        app_id="browser",
        display_name="Web Browser",
        executable="browser",
    )

    catalog = ApplicationCatalog()
    catalog.register(app)

    permissions = PermissionPolicy(level)
    manager = ApplicationManager(catalog, permissions)

    return manager, app


def test_authorized_open_calls_launch():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    result = manager.request_open("browser")
    assert result.decision is Decision.ALLOW

    adapter.execute(app, result)

    assert adapter.launched == ["browser"]
    assert adapter.closed == []


def test_approved_close_calls_close():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    pending = manager.request_close("browser")

    assert pending.decision is Decision.ASK
    assert pending.authorization_token is not None

    approved = manager.approve(pending.authorization_token)

    assert approved.decision is Decision.ALLOW

    adapter.execute(app, approved)

    assert adapter.closed == ["browser"]
    assert adapter.launched == []


@pytest.mark.parametrize(
    "level",
    [PermissionLevel.ASK_FIRST, PermissionLevel.CHAT_ONLY],
)
def test_unapproved_open_is_rejected(level):
    manager, app = make_setup(level)
    adapter = FakeApplicationAdapter(manager)

    result = manager.request_open("browser")

    assert result.decision in (Decision.ASK, Decision.DENY)

    with pytest.raises(PermissionError):
        adapter.execute(app, result)

    assert adapter.launched == []
    assert adapter.closed == []


def test_fabricated_allow_result_is_rejected():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    fabricated = ApplicationResult(
        decision=Decision.ALLOW,
        operation=ApplicationOperation.OPEN,
        app_id="browser",
        reason="Fake approval",
    )

    with pytest.raises(PermissionError):
        adapter.execute(app, fabricated)

    assert adapter.launched == []


def test_authorization_for_different_app_is_rejected():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    result = manager.request_open("browser")

    other_app = AppSpec(
        app_id="editor",
        display_name="Text Editor",
        executable="editor",
    )

    with pytest.raises(ValueError):
        adapter.execute(other_app, result)

    assert adapter.launched == []
    assert adapter.closed == []


def test_authorization_can_only_be_used_once():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    result = manager.request_open("browser")

    adapter.execute(app, result)

    with pytest.raises(PermissionError):
        adapter.execute(app, result)

    assert adapter.launched == ["browser"]


def test_invalid_application_is_rejected():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    result = manager.request_open("browser")

    with pytest.raises(TypeError):
        adapter.execute("browser", result)


def test_invalid_result_is_rejected():
    manager, app = make_setup()
    adapter = FakeApplicationAdapter(manager)

    with pytest.raises(TypeError):
        adapter.execute(app, "approved")


def test_adapter_requires_manager():
    with pytest.raises(TypeError):
        FakeApplicationAdapter("invalid")


def test_adapter_is_abstract():
    manager, _ = make_setup()

    with pytest.raises(TypeError):
        ApplicationAdapter(manager)
