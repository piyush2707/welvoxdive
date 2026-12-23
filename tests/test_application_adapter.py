
import pytest

from welvoxdive.application_adapter import ApplicationAdapter
from welvoxdive.application_manager import (
    ApplicationOperation,
    ApplicationResult,
)
from welvoxdive.applications import AppSpec
from welvoxdive.permissions import Decision


class FakeApplicationAdapter(ApplicationAdapter):
    """Test adapter that records operations without touching the OS."""

    def __init__(self):
        self.launched = []
        self.closed = []

    def launch(self, app):
        self.launched.append(app.app_id)

    def close(self, app):
        self.closed.append(app.app_id)


def make_app():
    return AppSpec(
        app_id="browser",
        display_name="Web Browser",
        executable="browser",
    )


def make_result(
    decision=Decision.ALLOW,
    operation=ApplicationOperation.OPEN,
    app_id="browser",
):
    return ApplicationResult(
        decision=decision,
        operation=operation,
        app_id=app_id,
        reason="Test authorization",
    )


def test_authorized_open_calls_launch():
    adapter = FakeApplicationAdapter()
    app = make_app()

    adapter.execute(app, make_result())

    assert adapter.launched == ["browser"]
    assert adapter.closed == []


def test_authorized_close_calls_close():
    adapter = FakeApplicationAdapter()
    app = make_app()

    adapter.execute(
        app,
        make_result(operation=ApplicationOperation.CLOSE),
    )

    assert adapter.closed == ["browser"]
    assert adapter.launched == []


@pytest.mark.parametrize(
    "decision",
    [Decision.ASK, Decision.DENY],
)
def test_unauthorized_operation_is_rejected(decision):
    adapter = FakeApplicationAdapter()

    with pytest.raises(PermissionError):
        adapter.execute(
            make_app(),
            make_result(decision=decision),
        )

    assert adapter.launched == []
    assert adapter.closed == []


def test_authorization_for_different_app_is_rejected():
    adapter = FakeApplicationAdapter()

    with pytest.raises(ValueError):
        adapter.execute(
            make_app(),
            make_result(app_id="editor"),
        )

    assert adapter.launched == []
    assert adapter.closed == []


def test_invalid_application_is_rejected():
    adapter = FakeApplicationAdapter()

    with pytest.raises(TypeError):
        adapter.execute("browser", make_result())


def test_invalid_result_is_rejected():
    adapter = FakeApplicationAdapter()

    with pytest.raises(TypeError):
        adapter.execute(make_app(), "approved")


def test_adapter_is_abstract():
    with pytest.raises(TypeError):
        ApplicationAdapter()
