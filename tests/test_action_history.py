
"""Tests for tamper-evident action history."""

from dataclasses import replace

import pytest

from welvoxdive.action_history import (
    ActionHistory,
    HistoryEvent,
)
from welvoxdive.actions import Action, ActionKind
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


def make_action(description="Click the save button"):
    return Action(ActionKind.CLICK, description)


def test_new_history_is_valid_and_empty():
    history = ActionHistory()

    assert history.entries == ()
    assert history.verify()
    assert history.latest_hash == history.GENESIS_HASH


def test_record_creates_a_valid_hash_chained_entry():
    history = ActionHistory()

    entry = history.record(
        make_action(),
        HistoryEvent.PERMISSION_CHECK,
        "Low-risk action allowed.",
        decision=Decision.ALLOW.value,
    )

    assert entry.sequence == 1
    assert entry.event is HistoryEvent.PERMISSION_CHECK
    assert entry.decision == "allow"
    assert entry.previous_hash == history.GENESIS_HASH
    assert len(entry.entry_hash) == 64
    assert history.latest_hash == entry.entry_hash
    assert history.verify()


def test_multiple_entries_link_to_previous_hash():
    history = ActionHistory()

    first = history.record(
        make_action("First action"),
        HistoryEvent.PERMISSION_CHECK,
        "Allowed.",
        decision="allow",
    )

    second = history.record(
        make_action("Second action"),
        HistoryEvent.EXECUTED,
        "Execution completed.",
    )

    assert second.sequence == 2
    assert second.previous_hash == first.entry_hash
    assert history.verify()


def test_history_detects_modified_record():
    history = ActionHistory()

    history.record(
        make_action(),
        HistoryEvent.PERMISSION_CHECK,
        "Allowed.",
        decision="allow",
    )

    original = history._entries[0]
    history._entries[0] = replace(
        original,
        description="Modified description",
    )

    assert not history.verify()


def test_history_detects_deleted_record():
    history = ActionHistory()

    history.record(
        make_action("First"),
        HistoryEvent.PERMISSION_CHECK,
        "Allowed.",
        decision="allow",
    )
    history.record(
        make_action("Second"),
        HistoryEvent.EXECUTED,
        "Completed.",
    )

    history._entries.pop(0)

    assert not history.verify()


def test_history_detects_reordered_records():
    history = ActionHistory()

    history.record(
        make_action("First"),
        HistoryEvent.PERMISSION_CHECK,
        "Allowed.",
        decision="allow",
    )
    history.record(
        make_action("Second"),
        HistoryEvent.EXECUTED,
        "Completed.",
    )

    history._entries.reverse()

    assert not history.verify()


def test_entries_are_returned_as_an_immutable_tuple():
    history = ActionHistory()

    history.record(
        make_action(),
        HistoryEvent.PERMISSION_CHECK,
        "Allowed.",
        decision="allow",
    )

    entries = history.entries

    assert isinstance(entries, tuple)

    with pytest.raises(AttributeError):
        entries.append(entries[0])


def test_permission_checks_are_recorded_automatically():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    verdict = policy.check(make_action())

    assert verdict.decision is Decision.ALLOW
    assert len(policy.history_entries) == 1

    entry = policy.history_entries[0]

    assert entry.event is HistoryEvent.PERMISSION_CHECK
    assert entry.decision == "allow"
    assert entry.description == "Click the save button"
    assert policy.verify_history()


def test_denied_permission_checks_are_recorded():
    policy = PermissionPolicy(PermissionLevel.CHAT_ONLY)

    verdict = policy.check(make_action())

    assert verdict.decision is Decision.DENY
    assert policy.history_entries[0].decision == "deny"
    assert policy.verify_history()


@pytest.mark.parametrize(
    "outcome",
    ["approved", "rejected", "executed", "failed"],
)
def test_action_outcomes_are_recorded(outcome):
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    action = make_action()

    policy.record_outcome(
        action,
        outcome,
        f"Action was {outcome}.",
    )

    entry = policy.history_entries[0]

    assert entry.event.value == outcome
    assert entry.reason == f"Action was {outcome}."
    assert entry.decision is None
    assert policy.verify_history()


def test_permission_checks_and_outcomes_share_one_chain():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    action = make_action()

    policy.check(action)
    policy.record_outcome(
        action,
        "executed",
        "The action completed.",
    )

    entries = policy.history_entries

    assert len(entries) == 2
    assert entries[0].event is HistoryEvent.PERMISSION_CHECK
    assert entries[1].event is HistoryEvent.EXECUTED
    assert entries[1].previous_hash == entries[0].entry_hash
    assert policy.verify_history()


def test_policy_can_use_a_shared_history():
    history = ActionHistory()
    policy = PermissionPolicy(
        PermissionLevel.TRUSTED,
        history=history,
    )

    policy.check(make_action())

    assert len(history.entries) == 1
    assert policy.verify_history()


def test_invalid_history_dependency_is_rejected():
    with pytest.raises(TypeError):
        PermissionPolicy(history=object())


def test_invalid_action_is_rejected():
    history = ActionHistory()

    with pytest.raises(TypeError):
        history.record(
            "not an action",
            HistoryEvent.EXECUTED,
            "Completed.",
        )


def test_invalid_event_is_rejected():
    history = ActionHistory()

    with pytest.raises(ValueError):
        history.record(
            make_action(),
            "unknown_event",
            "Invalid event.",
        )


def test_permission_event_requires_a_decision():
    history = ActionHistory()

    with pytest.raises(ValueError):
        history.record(
            make_action(),
            HistoryEvent.PERMISSION_CHECK,
            "Missing decision.",
        )


def test_empty_reason_is_rejected():
    history = ActionHistory()

    with pytest.raises(ValueError):
        history.record(
            make_action(),
            HistoryEvent.EXECUTED,
            "   ",
        )


def test_invalid_outcome_is_rejected():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    with pytest.raises(ValueError):
        policy.record_outcome(
            make_action(),
            "unknown",
            "Invalid outcome.",
        )


def test_invalid_action_outcome_dependency_is_rejected():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)

    with pytest.raises(TypeError):
        policy.record_outcome(
            "not an action",
            "executed",
            "Invalid action.",
        )
