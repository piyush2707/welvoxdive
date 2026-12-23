import pytest

from welvoxdive.input_adapter import InputAdapter
from welvoxdive.input_control import (
    InputController,
    InputOperation,
    InputResult,
)
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


class FakeInputAdapter(InputAdapter):
    """Test adapter that records input without controlling the OS."""

    def __init__(self, controller):
        super().__init__(controller)
        self.events = []

    def move_mouse(self, x, y):
        self.events.append(("move_mouse", x, y))

    def click(self, x, y, button):
        self.events.append(("click", x, y, button))

    def scroll(self, amount):
        self.events.append(("scroll", amount))

    def type_text(self, text):
        self.events.append(("type_text", text))

    def press_key(self, key):
        self.events.append(("press_key", key))


def make_setup():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = InputController(policy)
    adapter = FakeInputAdapter(controller)
    return controller, adapter


def test_adapter_requires_controller():
    with pytest.raises(TypeError):
        FakeInputAdapter("invalid")


def test_adapter_executes_authorized_mouse_movement():
    controller, adapter = make_setup()

    result = controller.request_move_mouse(100, 200)
    adapter.execute(result)

    assert adapter.events == [("move_mouse", 100, 200)]


def test_adapter_executes_authorized_scroll():
    controller, adapter = make_setup()

    result = controller.request_scroll(3)
    adapter.execute(result)

    assert adapter.events == [("scroll", 3)]


def test_approved_click_is_executed():
    controller, adapter = make_setup()

    pending = controller.request_click(10, 20)
    approved = controller.approve(pending.authorization_token)

    adapter.execute(approved)

    assert adapter.events == [("click", 10, 20, "left")]


def test_approved_text_is_executed():
    controller, adapter = make_setup()

    pending = controller.request_type_text("hello")
    approved = controller.approve(pending.authorization_token)

    adapter.execute(approved)

    assert adapter.events == [("type_text", "hello")]


def test_approved_key_press_is_executed():
    controller, adapter = make_setup()

    pending = controller.request_press_key("ENTER")
    approved = controller.approve(pending.authorization_token)

    adapter.execute(approved)

    assert adapter.events == [("press_key", "ENTER")]


def test_unapproved_input_is_rejected():
    controller, adapter = make_setup()

    pending = controller.request_click(10, 20)

    with pytest.raises(PermissionError):
        adapter.execute(pending)

    assert adapter.events == []


def test_rejected_input_is_not_executed():
    controller, adapter = make_setup()

    pending = controller.request_type_text("hello")
    rejected = controller.reject(pending.authorization_token)

    with pytest.raises(PermissionError):
        adapter.execute(rejected)

    assert adapter.events == []


def test_fabricated_authorization_is_rejected():
    controller, adapter = make_setup()

    fabricated = InputResult(
        decision=Decision.ALLOW,
        operation=InputOperation.MOVE_MOUSE,
        reason="Fake approval",
        authorization_token="fake-token",
    )

    with pytest.raises(PermissionError):
        adapter.execute(fabricated)

    assert adapter.events == []


def test_authorization_cannot_be_reused():
    controller, adapter = make_setup()

    result = controller.request_move_mouse(10, 20)

    adapter.execute(result)

    with pytest.raises(PermissionError):
        adapter.execute(result)

    assert adapter.events == [("move_mouse", 10, 20)]


def test_emergency_stop_blocks_execution():
    controller, adapter = make_setup()

    result = controller.request_move_mouse(10, 20)
    controller._permissions.emergency_stop()

    with pytest.raises(PermissionError):
        adapter.execute(result)

    assert adapter.events == []


def test_adapter_is_abstract():
    controller, _ = make_setup()

    with pytest.raises(TypeError):
        InputAdapter(controller)


def test_invalid_result_is_rejected():
    controller, adapter = make_setup()

    with pytest.raises(TypeError):
        adapter.execute("approved")
