import pytest

import welvoxdive
from welvoxdive.actions import SENSITIVE_KINDS, Action, ActionKind
from welvoxdive.permissions import Decision, PermissionLevel, PermissionPolicy

LOW_RISK = [
    ActionKind.READ_FILE,
    ActionKind.OPEN_APP,
    ActionKind.MOVE_MOUSE,
    ActionKind.SCROLL,
]


def act(kind, **kw):
    return Action(kind, "test action", **kw)


def decide(policy, kind, **kw):
    return policy.check(act(kind, **kw)).decision


def test_version():
    assert welvoxdive.__version__ == "0.0.1"


def test_new_policy_is_chat_only_and_denies_everything_but_answers():
    policy = PermissionPolicy()
    assert policy.level is PermissionLevel.CHAT_ONLY
    assert decide(policy, ActionKind.ANSWER) is Decision.ALLOW

    for kind in ActionKind:
        if kind is not ActionKind.ANSWER:
            assert decide(policy, kind) is Decision.DENY


def test_observe_reads_screen_only_with_permission():
    policy = PermissionPolicy(PermissionLevel.OBSERVE)
    assert decide(policy, ActionKind.READ_SCREEN) is Decision.DENY

    policy.screen_capture = True
    assert decide(policy, ActionKind.READ_SCREEN) is Decision.ALLOW
    assert decide(policy, ActionKind.CLICK) is Decision.DENY
    assert decide(policy, ActionKind.DELETE_FILE) is Decision.DENY


def test_level_zero_cannot_read_screen_even_if_allowed():
    policy = PermissionPolicy(
        PermissionLevel.CHAT_ONLY,
        screen_capture=True,
    )
    assert decide(policy, ActionKind.READ_SCREEN) is Decision.DENY


@pytest.mark.parametrize("kind", LOW_RISK)
def test_ask_first_asks_for_everything(kind):
    policy = PermissionPolicy(PermissionLevel.ASK_FIRST)
    assert decide(policy, kind) is Decision.ASK


@pytest.mark.parametrize("kind", LOW_RISK)
def test_trusted_allows_low_risk(kind):
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    assert decide(policy, kind) is Decision.ALLOW


@pytest.mark.parametrize(
    "kind",
    sorted(SENSITIVE_KINDS, key=lambda item: item.value),
)
@pytest.mark.parametrize(
    "level",
    [PermissionLevel.ASK_FIRST, PermissionLevel.TRUSTED],
)
def test_sensitive_actions_always_ask(kind, level):
    policy = PermissionPolicy(level, screen_capture=True)
    assert decide(policy, kind) is Decision.ASK


def test_keyboard_and_mouse_sensitive_actions_always_ask():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    assert decide(policy, ActionKind.CLICK) is Decision.ASK
    assert decide(policy, ActionKind.TYPE_TEXT) is Decision.ASK
    assert decide(policy, ActionKind.PRESS_KEY) is Decision.ASK


def test_untrusted_content_is_never_allowed():
    policy = PermissionPolicy(
        PermissionLevel.TRUSTED,
        screen_capture=True,
    )

    for kind in ActionKind:
        if kind is not ActionKind.ANSWER:
            assert decide(
                policy,
                kind,
                from_untrusted_content=True,
            ) is Decision.DENY


def test_emergency_stop_denies_everything_until_resume():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    assert decide(policy, ActionKind.MOVE_MOUSE) is Decision.ALLOW

    policy.emergency_stop()
    assert policy.stopped
    assert decide(policy, ActionKind.MOVE_MOUSE) is Decision.DENY
    assert decide(policy, ActionKind.ANSWER) is Decision.DENY

    policy.resume()
    assert decide(policy, ActionKind.MOVE_MOUSE) is Decision.ALLOW


def test_extra_always_ask_can_add_but_not_remove():
    policy = PermissionPolicy(
        PermissionLevel.TRUSTED,
        extra_always_ask=[ActionKind.MOVE_MOUSE],
    )

    assert decide(policy, ActionKind.MOVE_MOUSE) is Decision.ASK
    assert decide(policy, ActionKind.DELETE_FILE) is Decision.ASK
    assert SENSITIVE_KINDS <= policy.always_ask


def test_every_check_is_logged():
    policy = PermissionPolicy(PermissionLevel.ASK_FIRST)

    policy.check(Action(ActionKind.MOVE_MOUSE, "move pointer"))
    policy.check(Action(ActionKind.ANSWER, "reply to user"))

    log = policy.audit
    assert [entry.kind for entry in log] == [
        ActionKind.MOVE_MOUSE,
        ActionKind.ANSWER,
    ]
    assert log[0].decision is Decision.ASK
    assert log[0].description == "move pointer"
    assert log[0].time.tzinfo is not None


def test_audit_log_cannot_be_edited_from_outside():
    policy = PermissionPolicy()
    policy.check(act(ActionKind.ANSWER))
    assert isinstance(policy.audit, tuple)


def test_set_level_changes_decisions():
    policy = PermissionPolicy()

    assert decide(policy, ActionKind.MOVE_MOUSE) is Decision.DENY

    policy.set_level(PermissionLevel.TRUSTED)
    assert decide(policy, ActionKind.MOVE_MOUSE) is Decision.ALLOW


def test_invalid_level_is_rejected():
    with pytest.raises(ValueError):
        PermissionPolicy(7)


def test_action_needs_a_description_and_a_real_kind():
    with pytest.raises(ValueError):
        Action(ActionKind.CLICK, "   ")

    with pytest.raises(TypeError):
        Action("click", "click something")


def test_is_sensitive_flag():
    assert Action(ActionKind.DELETE_FILE, "delete a file").is_sensitive
    assert Action(ActionKind.CLICK, "click a button").is_sensitive
    assert Action(ActionKind.TYPE_TEXT, "type text").is_sensitive
    assert Action(ActionKind.PRESS_KEY, "press enter").is_sensitive
    assert not Action(ActionKind.MOVE_MOUSE, "move pointer").is_sensitive
