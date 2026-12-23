import pytest

from welvoxdive.input_control import (
    InputController,
    InputOperation,
)
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


def make_controller(level=PermissionLevel.TRUSTED):
    policy = PermissionPolicy(level)
    return InputController(policy), policy


def test_controller_requires_permission_policy():
    with pytest.raises(TypeError):
        InputController("invalid")


def test_trusted_level_allows_mouse_movement():
    controller, policy = make_controller()
    result = controller.request_move_mouse(100, 200)

    assert result.decision is Decision.ALLOW
    assert result.approved
    assert result.operation is InputOperation.MOVE_MOUSE
    assert policy.audit[-1].decision is Decision.ALLOW


def test_trusted_level_allows_scrolling():
    controller, _ = make_controller()
    result = controller.request_scroll(3)

    assert result.decision is Decision.ALLOW
    assert result.approved


@pytest.mark.parametrize(
    "request_fn",
    [
        lambda c: c.request_click(10, 20),
        lambda c: c.request_type_text("hello"),
    ],
)
def test_trusted_level_allows_existing_low_risk_input(request_fn):
    controller, _ = make_controller()
    result = request_fn(controller)

    assert result.decision is Decision.ALLOW
    assert result.approved


def test_keyboard_key_press_requires_approval():
    controller, _ = make_controller()
    result = controller.request_press_key("ENTER")

    assert result.decision is Decision.ASK
    assert not result.approved
    assert result.authorization_token is not None


def test_approved_key_press_gets_authorization():
    controller, _ = make_controller()

    pending = controller.request_press_key("ENTER")
    approved = controller.approve(pending.authorization_token)

    assert approved.decision is Decision.ALLOW
    assert approved.approved
    assert approved.operation is InputOperation.PRESS_KEY


def test_rejected_request_cannot_be_executed():
    controller, _ = make_controller()

    pending = controller.request_press_key("ENTER")
    rejected = controller.reject(pending.authorization_token)

    assert rejected.decision is Decision.DENY
    assert not rejected.approved


def test_ask_first_requires_approval_for_mouse_movement():
    controller, _ = make_controller(PermissionLevel.ASK_FIRST)

    pending = controller.request_move_mouse(1, 2)

    assert pending.decision is Decision.ASK

    approved = controller.approve(pending.authorization_token)

    assert approved.decision is Decision.ALLOW
    assert approved.approved


def test_chat_only_denies_mouse_movement():
    controller, _ = make_controller(PermissionLevel.CHAT_ONLY)
    result = controller.request_move_mouse(1, 2)

    assert result.decision is Decision.DENY
    assert not result.approved


def test_emergency_stop_denies_new_input():
    controller, policy = make_controller()
    policy.emergency_stop()

    result = controller.request_move_mouse(1, 2)

    assert result.decision is Decision.DENY
    assert not result.approved


def test_emergency_stop_blocks_existing_authorization():
    controller, policy = make_controller()

    result = controller.request_move_mouse(10, 20)
    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            result.authorization_token,
            InputOperation.MOVE_MOUSE,
        )


def test_authorization_can_only_be_consumed_once():
    controller, _ = make_controller()
    result = controller.request_move_mouse(10, 20)

    controller.consume_authorization(
        result.authorization_token,
        InputOperation.MOVE_MOUSE,
    )

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            result.authorization_token,
            InputOperation.MOVE_MOUSE,
        )


def test_wrong_operation_does_not_consume_authorization():
    controller, _ = make_controller()
    result = controller.request_move_mouse(10, 20)

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            result.authorization_token,
            InputOperation.SCROLL,
        )

    request = controller.consume_authorization(
        result.authorization_token,
        InputOperation.MOVE_MOUSE,
    )

    assert request.x == 10
    assert request.y == 20


def test_unknown_approval_token_is_rejected():
    controller, _ = make_controller()

    with pytest.raises(KeyError):
        controller.approve("unknown-token")


def test_unknown_rejection_token_is_rejected():
    controller, _ = make_controller()

    with pytest.raises(KeyError):
        controller.reject("unknown-token")


@pytest.mark.parametrize(
    "x,y",
    [
        (-1, 0),
        (0, -1),
        (True, 0),
        (0, False),
        (1.5, 2),
    ],
)
def test_invalid_mouse_coordinates_are_rejected(x, y):
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_move_mouse(x, y)


def test_invalid_click_button_is_rejected():
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_click(10, 20, "sideways")


@pytest.mark.parametrize("amount", [0, True, False, 1.5])
def test_invalid_scroll_amount_is_rejected(amount):
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_scroll(amount)


@pytest.mark.parametrize("text", ["", "hello\x00world", None])
def test_invalid_text_is_rejected(text):
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_type_text(text)


@pytest.mark.parametrize("key", ["", "ENTER\n", "bad key", None])
def test_invalid_key_is_rejected(key):
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_press_key(key)


def test_input_requests_are_recorded_in_audit_log():
    controller, policy = make_controller()

    controller.request_click(10, 20)

    assert len(policy.audit) == 1
    assert policy.audit[0].decision is Decision.ALLOW
