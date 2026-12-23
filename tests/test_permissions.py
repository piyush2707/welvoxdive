import pytest

import welvoxdive
from welvoxdive.actions import SENSITIVE_KINDS, Action, ActionKind
from welvoxdive.permissions import Decision, PermissionLevel, PermissionPolicy

LOW_RISK = [
    ActionKind.READ_FILE,
    ActionKind.OPEN_APP,
    ActionKind.CLICK,
    ActionKind.TYPE_TEXT,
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
    p = PermissionPolicy()
    assert p.level is PermissionLevel.CHAT_ONLY
    assert decide(p, ActionKind.ANSWER) is Decision.ALLOW

    for kind in ActionKind:
        if kind is not ActionKind.ANSWER:
            assert decide(p, kind) is Decision.DENY, kind


def test_observe_reads_screen_only_with_permission():
    p = PermissionPolicy(PermissionLevel.OBSERVE)
    assert decide(p, ActionKind.READ_SCREEN) is Decision.DENY

    p.screen_capture = True

    assert decide(p, ActionKind.READ_SCREEN) is Decision.ALLOW
    assert decide(p, ActionKind.CLICK) is Decision.DENY
    assert decide(p, ActionKind.DELETE_FILE) is Decision.DENY


def test_level_zero_cannot_read_screen_even_if_allowed():
    p = PermissionPolicy(PermissionLevel.CHAT_ONLY, screen_capture=True)
    assert decide(p, ActionKind.READ_SCREEN) is Decision.DENY


@pytest.mark.parametrize("kind", LOW_RISK)
def test_ask_first_asks_for_everything(kind):
    p = PermissionPolicy(PermissionLevel.ASK_FIRST)
    assert decide(p, kind) is Decision.ASK


@pytest.mark.parametrize("kind", LOW_RISK)
def test_trusted_allows_low_risk(kind):
    p = PermissionPolicy(PermissionLevel.TRUSTED)
    assert decide(p, kind) is Decision.ALLOW


@pytest.mark.parametrize(
    "kind",
    sorted(SENSITIVE_KINDS, key=lambda k: k.value),
)
@pytest.mark.parametrize(
    "level",
    [PermissionLevel.ASK_FIRST, PermissionLevel.TRUSTED],
)
def test_sensitive_actions_always_ask(kind, level):
    p = PermissionPolicy(level, screen_capture=True)
    assert decide(p, kind) is Decision.ASK


def test_keyboard_key_press_always_requires_approval():
    p = PermissionPolicy(PermissionLevel.TRUSTED)
    assert decide(p, ActionKind.PRESS_KEY) is Decision.ASK


def test_untrusted_content_is_never_allowed():
    p = PermissionPolicy(PermissionLevel.TRUSTED, screen_capture=True)

    for kind in ActionKind:
        if kind is not ActionKind.ANSWER:
            assert decide(
                p,
                kind,
                from_untrusted_content=True,
            ) is Decision.DENY, kind


def test_emergency_stop_denies_everything_until_resume():
    p = PermissionPolicy(PermissionLevel.TRUSTED)

    assert decide(p, ActionKind.CLICK) is Decision.ALLOW

    p.emergency_stop()

    assert p.stopped
    assert decide(p, ActionKind.CLICK) is Decision.DENY
    assert decide(p, ActionKind.ANSWER) is Decision.DENY

    p.resume()

    assert decide(p, ActionKind.CLICK) is Decision.ALLOW


def test_extra_always_ask_can_add_but_not_remove():
    p = PermissionPolicy(
        PermissionLevel.TRUSTED,
        extra_always_ask=[ActionKind.CLICK],
    )

    assert decide(p, ActionKind.CLICK) is Decision.ASK
    assert decide(p, ActionKind.DELETE_FILE) is Decision.ASK
    assert SENSITIVE_KINDS <= p.always_ask


def test_every_check_is_logged():
    p = PermissionPolicy(PermissionLevel.ASK_FIRST)

    p.check(Action(ActionKind.CLICK, "click the save button"))
    p.check(Action(ActionKind.ANSWER, "reply to the user"))

    log = p.audit

    assert [e.kind for e in log] == [
        ActionKind.CLICK,
        ActionKind.ANSWER,
    ]
    assert log[0].decision is Decision.ASK
    assert log[0].description == "click the save button"
    assert log[0].time.tzinfo is not None


def test_audit_log_cannot_be_edited_from_outside():
    p = PermissionPolicy()
    p.check(act(ActionKind.ANSWER))
    assert isinstance(p.audit, tuple)


def test_set_level_changes_decisions():
    p = PermissionPolicy()

    assert decide(p, ActionKind.CLICK) is Decision.DENY

    p.set_level(3)

    assert decide(p, ActionKind.CLICK) is Decision.ALLOW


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
    assert Action(ActionKind.PRESS_KEY, "press enter").is_sensitive
    assert not Action(ActionKind.CLICK, "click a button").is_sensitive
    assert not Action(ActionKind.TYPE_TEXT, "type text").is_sensitive
