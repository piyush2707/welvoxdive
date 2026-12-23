
"""Tests for permission-controlled background automation."""

from datetime import datetime, timedelta, timezone

import pytest

from welvoxdive.actions import Action, ActionKind
from welvoxdive.background_automation import (
    BackgroundAutomationController,
    TaskState,
)
from welvoxdive.permissions import Decision, PermissionLevel, PermissionPolicy


def make_action():
    return Action(ActionKind.OPEN_APP, "Open the approved application.")


def future_time():
    return datetime.now(timezone.utc) + timedelta(minutes=5)


def make_sensitive_action():
    return Action(ActionKind.RUN_COMMAND, "Run an approved command.")


def schedule_sensitive_task(controller, callback, run_at):
    """Create a sensitive schedule using explicit approval."""
    result = controller.schedule(
        make_sensitive_action(),
        callback,
        run_at,
    )

    assert result.decision is Decision.ASK
    assert result.approval_token

    approved = controller.approve_schedule(result.approval_token)

    assert approved.decision is Decision.ALLOW
    assert approved.task_id

    return approved


def test_trusted_policy_schedules_low_risk_task():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = BackgroundAutomationController(policy)

    result = controller.schedule(
        make_action(),
        lambda: "opened",
        future_time(),
    )

    assert result.decision is Decision.ALLOW
    assert result.task_id
    assert len(controller.tasks) == 1


def test_ask_first_requires_approval_to_create_schedule():
    policy = PermissionPolicy(PermissionLevel.ASK_FIRST)
    controller = BackgroundAutomationController(policy)

    result = controller.schedule(
        make_action(),
        lambda: "opened",
        future_time(),
    )

    assert result.decision is Decision.ASK
    assert result.approval_token
    assert controller.tasks == ()

    approved = controller.approve_schedule(result.approval_token)

    assert approved.decision is Decision.ALLOW
    assert approved.task_id
    assert len(controller.tasks) == 1


def test_schedule_approval_is_single_use():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.ASK_FIRST)
    )

    result = controller.schedule(
        make_action(),
        lambda: None,
        future_time(),
    )

    controller.approve_schedule(result.approval_token)

    with pytest.raises(KeyError):
        controller.approve_schedule(result.approval_token)


def test_chat_only_denies_schedule():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.CHAT_ONLY)
    )

    result = controller.schedule(
        make_action(),
        lambda: None,
        future_time(),
    )

    assert result.decision is Decision.DENY
    assert controller.tasks == ()


def test_due_task_executes_when_policy_allows():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    calls = []

    start = datetime.now(timezone.utc)
    controller.schedule(
        make_action(),
        lambda: calls.append("ran") or "complete",
        start,
    )

    results = controller.run_due(start)

    assert len(results) == 1
    assert results[0].decision is Decision.ALLOW
    assert results[0].executed
    assert results[0].value == "complete"
    assert calls == ["ran"]
    assert controller.tasks == ()


def test_future_task_does_not_execute_early():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    calls = []
    start = datetime.now(timezone.utc)

    controller.schedule(
        make_action(),
        lambda: calls.append("ran"),
        start + timedelta(minutes=10),
    )

    assert controller.run_due(start) == ()
    assert calls == []


def test_sensitive_task_requires_approval_when_due():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    calls = []
    start = datetime.now(timezone.utc)

    scheduled = controller.schedule(
        make_sensitive_action(),
        lambda: calls.append("ran"),
        start,
    )

    assert scheduled.decision is Decision.ASK

    approved_schedule = controller.approve_schedule(
        scheduled.approval_token
    )

    assert approved_schedule.decision is Decision.ALLOW

    results = controller.run_due(start)

    assert results[0].decision is Decision.ASK
    assert results[0].approval_token
    assert calls == []

    executed = controller.approve_execution(
        results[0].approval_token
    )

    assert executed.decision is Decision.ALLOW
    assert executed.executed
    assert calls == ["ran"]


def test_execution_approval_is_single_use():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    start = datetime.now(timezone.utc)

    schedule_sensitive_task(controller, lambda: None, start)

    result = controller.run_due(start)[0]

    assert result.decision is Decision.ASK
    assert result.approval_token

    controller.approve_execution(result.approval_token)

    with pytest.raises(KeyError):
        controller.approve_execution(result.approval_token)


def test_wrong_or_empty_execution_token_is_rejected():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )

    with pytest.raises(ValueError):
        controller.approve_execution("")

    with pytest.raises(KeyError):
        controller.approve_execution("not-a-real-token")


def test_recurring_task_runs_only_up_to_max_runs():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    calls = []
    start = datetime.now(timezone.utc)

    controller.schedule(
        make_action(),
        lambda: calls.append("ran"),
        start,
        interval_seconds=10,
        max_runs=3,
    )

    first = controller.run_due(start)
    assert first[0].executed

    second_time = start + timedelta(seconds=10)
    second = controller.run_due(second_time)
    assert second[0].executed

    third_time = start + timedelta(seconds=20)
    third = controller.run_due(third_time)
    assert third[0].executed

    assert calls == ["ran", "ran", "ran"]
    assert controller.tasks == ()


def test_recurring_task_waits_for_next_interval():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    calls = []
    start = datetime.now(timezone.utc)

    controller.schedule(
        make_action(),
        lambda: calls.append("ran"),
        start,
        interval_seconds=30,
        max_runs=2,
    )

    controller.run_due(start)

    assert controller.run_due(start + timedelta(seconds=10)) == ()
    assert calls == ["ran"]


def test_cancel_removes_task():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )

    result = controller.schedule(
        make_action(),
        lambda: None,
        future_time(),
    )

    assert controller.cancel(result.task_id)
    assert not controller.cancel(result.task_id)
    assert controller.tasks == ()


def test_cancel_invalidates_pending_execution_approval():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    start = datetime.now(timezone.utc)

    scheduled = schedule_sensitive_task(
        controller,
        lambda: None,
        start,
    )

    due = controller.run_due(start)[0]

    assert due.decision is Decision.ASK
    assert due.approval_token

    assert controller.cancel(scheduled.task_id)

    with pytest.raises(KeyError):
        controller.approve_execution(due.approval_token)


def test_pause_blocks_execution_and_clears_approvals():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    calls = []
    start = datetime.now(timezone.utc)

    controller.schedule(
        make_action(),
        lambda: calls.append("ran"),
        start,
    )

    controller.pause()

    assert controller.state is TaskState.PAUSED
    assert controller.run_due(start) == ()
    assert calls == []


def test_resume_requires_global_policy_to_be_running():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = BackgroundAutomationController(policy)

    controller.pause()
    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.resume()

    policy.resume()
    controller.resume()

    assert controller.state is TaskState.ACTIVE


def test_emergency_stop_pauses_controller():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = BackgroundAutomationController(policy)

    controller.emergency_stop()

    assert controller.state is TaskState.PAUSED
    assert controller.run_due() == ()


def test_emergency_stop_invalidates_pending_schedule_approval():
    policy = PermissionPolicy(PermissionLevel.ASK_FIRST)
    controller = BackgroundAutomationController(policy)

    result = controller.schedule(
        make_action(),
        lambda: None,
        future_time(),
    )

    controller.emergency_stop()

    with pytest.raises(PermissionError):
        controller.approve_schedule(result.approval_token)


def test_emergency_stop_invalidates_pending_execution_approval():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = BackgroundAutomationController(policy)
    start = datetime.now(timezone.utc)

    schedule_sensitive_task(controller, lambda: None, start)

    result = controller.run_due(start)[0]

    assert result.decision is Decision.ASK
    assert result.approval_token

    controller.emergency_stop()

    with pytest.raises(PermissionError):
        controller.approve_execution(result.approval_token)


def test_invalid_schedule_inputs_are_rejected():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )

    with pytest.raises(TypeError):
        controller.schedule(
            "not-an-action",
            lambda: None,
            future_time(),
        )

    with pytest.raises(TypeError):
        controller.schedule(
            make_action(),
            None,
            future_time(),
        )

    with pytest.raises(ValueError):
        controller.schedule(
            make_action(),
            lambda: None,
            datetime.now(),
        )

    with pytest.raises(ValueError):
        controller.schedule(
            make_action(),
            lambda: None,
            future_time(),
            interval_seconds=0,
        )

    with pytest.raises(ValueError):
        controller.schedule(
            make_action(),
            lambda: None,
            future_time(),
            max_runs=2,
        )

    with pytest.raises(ValueError):
        controller.schedule(
            make_action(),
            lambda: None,
            future_time(),
            interval_seconds=5,
            max_runs=0,
        )


def test_invalid_run_due_time_is_rejected():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )

    with pytest.raises(ValueError):
        controller.run_due(datetime.now())


def test_callback_failure_is_reported_and_task_is_removed():
    controller = BackgroundAutomationController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )
    start = datetime.now(timezone.utc)

    def failing_callback():
        raise RuntimeError("callback failed")

    controller.schedule(
        make_action(),
        failing_callback,
        start,
    )

    result = controller.run_due(start)[0]

    assert result.decision is Decision.ALLOW
    assert not result.executed
    assert "RuntimeError" in result.error
    assert controller.tasks == ()
