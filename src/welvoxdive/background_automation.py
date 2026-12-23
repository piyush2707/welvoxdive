
"""Permission-controlled background task scheduling.

This module provides a deterministic scheduler. The host application must
call run_due() periodically; this module does not create background threads
or execute operating-system actions by itself.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Callable

from .actions import Action
from .permissions import Decision, PermissionPolicy


class TaskState(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"


@dataclass(frozen=True)
class BackgroundTask:
    """Public, immutable description of a scheduled task."""

    task_id: str
    action: Action
    run_at: datetime
    interval_seconds: float | None
    max_runs: int


@dataclass(frozen=True)
class TaskResult:
    """Result of checking or executing one scheduled task."""

    decision: Decision
    task_id: str
    reason: str
    executed: bool = False
    value: Any = None
    error: str | None = None
    approval_token: str | None = None


@dataclass
class _TaskRecord:
    task: BackgroundTask
    callback: Callable[[], Any]
    runs_completed: int = 0
    pending_token: str | None = None


@dataclass(frozen=True)
class _PendingSchedule:
    action: Action
    callback: Callable[[], Any]
    run_at: datetime
    interval_seconds: float | None
    max_runs: int


class BackgroundAutomationController:
    """Schedule tasks and authorize each execution through PermissionPolicy."""

    def __init__(self, policy: PermissionPolicy) -> None:
        if not isinstance(policy, PermissionPolicy):
            raise TypeError("policy must be a PermissionPolicy.")

        self._policy = policy
        self._tasks: dict[str, _TaskRecord] = {}
        self._pending_schedules: dict[str, _PendingSchedule] = {}
        self._pending_executions: dict[str, str] = {}
        self._paused = False

    @property
    def state(self) -> TaskState:
        return TaskState.PAUSED if self._paused else TaskState.ACTIVE

    @property
    def tasks(self) -> tuple[BackgroundTask, ...]:
        return tuple(record.task for record in self._tasks.values())

    def schedule(
        self,
        action: Action,
        callback: Callable[[], Any],
        run_at: datetime,
        *,
        interval_seconds: float | None = None,
        max_runs: int = 1,
    ) -> TaskResult:
        """Schedule a one-time or recurring action.

        Sensitive actions may require approval to create the schedule and
        may require approval again when each execution becomes due.
        """

        self._validate_schedule(
            action,
            callback,
            run_at,
            interval_seconds,
            max_runs,
        )

        if self._paused or self._policy.stopped:
            return TaskResult(
                Decision.DENY,
                "",
                "Background automation is stopped or paused.",
            )

        verdict = self._policy.check(action)

        if verdict.decision is Decision.DENY:
            return TaskResult(Decision.DENY, "", verdict.reason)

        if verdict.decision is Decision.ASK:
            token = secrets.token_urlsafe(32)
            self._pending_schedules[token] = _PendingSchedule(
                action=action,
                callback=callback,
                run_at=run_at,
                interval_seconds=interval_seconds,
                max_runs=max_runs,
            )
            return TaskResult(
                Decision.ASK,
                "",
                verdict.reason,
                approval_token=token,
            )

        task = self._create_task(
            action,
            callback,
            run_at,
            interval_seconds,
            max_runs,
        )
        return TaskResult(
            Decision.ALLOW,
            task.task_id,
            "Task scheduled.",
        )

    def approve_schedule(self, approval_token: str) -> TaskResult:
        """Approve creation of a pending schedule."""
        if not isinstance(approval_token, str) or not approval_token:
            raise ValueError("A valid approval token is required.")

        if self._paused or self._policy.stopped:
            raise PermissionError("Background automation is stopped.")

        pending = self._pending_schedules.get(approval_token)
        if pending is None:
            raise KeyError("Unknown or expired schedule approval.")

        verdict = self._policy.check(pending.action)
        if verdict.decision is Decision.DENY:
            del self._pending_schedules[approval_token]
            return TaskResult(Decision.DENY, "", verdict.reason)

        del self._pending_schedules[approval_token]
        task = self._create_task(
            pending.action,
            pending.callback,
            pending.run_at,
            pending.interval_seconds,
            pending.max_runs,
        )
        return TaskResult(
            Decision.ALLOW,
            task.task_id,
            "Schedule creation explicitly approved.",
        )

    def cancel(self, task_id: str) -> bool:
        """Cancel a task and invalidate any pending execution approval."""
        if not isinstance(task_id, str) or not task_id:
            raise ValueError("task_id must be a non-empty string.")

        record = self._tasks.pop(task_id, None)
        if record is None:
            return False

        if record.pending_token is not None:
            self._pending_executions.pop(record.pending_token, None)

        return True

    def run_due(self, now: datetime | None = None) -> tuple[TaskResult, ...]:
        """Check due tasks and execute only actions currently authorized.

        Call this method periodically from the host application's event loop
        or scheduler. A task that needs approval remains pending until the
        user calls approve_execution().
        """
        current_time = now or datetime.now(timezone.utc)
        self._validate_datetime(current_time, "now")

        if self._paused or self._policy.stopped:
            return ()

        results: list[TaskResult] = []

        due_records = sorted(
            (
                record
                for record in self._tasks.values()
                if record.task.run_at <= current_time
                and record.pending_token is None
            ),
            key=lambda record: record.task.run_at,
        )

        for record in due_records:
            if record.task.task_id not in self._tasks:
                continue

            verdict = self._policy.check(record.task.action)

            if verdict.decision is Decision.DENY:
                results.append(
                    TaskResult(
                        Decision.DENY,
                        record.task.task_id,
                        verdict.reason,
                    )
                )
                self._advance(record, current_time)
                continue

            if verdict.decision is Decision.ASK:
                token = secrets.token_urlsafe(32)
                record.pending_token = token
                self._pending_executions[token] = record.task.task_id
                results.append(
                    TaskResult(
                        Decision.ASK,
                        record.task.task_id,
                        verdict.reason,
                        approval_token=token,
                    )
                )
                continue

            results.append(self._execute(record, current_time))

        return tuple(results)

    def approve_execution(self, approval_token: str) -> TaskResult:
        """Approve and execute one due task exactly once."""
        if not isinstance(approval_token, str) or not approval_token:
            raise ValueError("A valid approval token is required.")

        if self._paused or self._policy.stopped:
            raise PermissionError("Background automation is stopped.")

        task_id = self._pending_executions.get(approval_token)
        if task_id is None:
            raise KeyError("Unknown or expired execution approval.")

        record = self._tasks.get(task_id)
        if record is None or record.pending_token != approval_token:
            self._pending_executions.pop(approval_token, None)
            raise KeyError("The scheduled task no longer exists.")

        # Recheck the policy so a changed permission level can still deny it.
        verdict = self._policy.check(record.task.action)
        if verdict.decision is Decision.DENY:
            self._pending_executions.pop(approval_token, None)
            record.pending_token = None
            self._advance(record, datetime.now(timezone.utc))
            return TaskResult(Decision.DENY, task_id, verdict.reason)

        self._pending_executions.pop(approval_token, None)
        record.pending_token = None
        return self._execute(record, datetime.now(timezone.utc))

    def pause(self) -> None:
        """Pause scheduling and invalidate outstanding approvals."""
        self._paused = True
        self._pending_schedules.clear()
        self._pending_executions.clear()

        for record in self._tasks.values():
            record.pending_token = None

    def resume(self) -> None:
        """Resume scheduling only after the global policy has resumed."""
        if self._policy.stopped:
            raise PermissionError("Resume the global permission policy first.")
        self._paused = False

    def emergency_stop(self) -> None:
        """Pause all scheduled work and invalidate pending approvals."""
        self.pause()

    def _create_task(
        self,
        action: Action,
        callback: Callable[[], Any],
        run_at: datetime,
        interval_seconds: float | None,
        max_runs: int,
    ) -> BackgroundTask:
        task = BackgroundTask(
            task_id=secrets.token_urlsafe(16),
            action=action,
            run_at=run_at,
            interval_seconds=interval_seconds,
            max_runs=max_runs,
        )
        self._tasks[task.task_id] = _TaskRecord(task, callback)
        return task

    def _execute(
        self,
        record: _TaskRecord,
        now: datetime,
    ) -> TaskResult:
        task_id = record.task.task_id

        # Do not run callbacks after a stop or pause.
        if self._paused or self._policy.stopped:
            return TaskResult(
                Decision.DENY,
                task_id,
                "Execution blocked by the emergency stop.",
            )

        try:
            value = record.callback()
        except Exception as exc:
            self._advance(record, now)
            return TaskResult(
                Decision.ALLOW,
                task_id,
                "Action was authorized, but its callback failed.",
                error=f"{type(exc).__name__}: {exc}",
            )

        self._advance(record, now)
        return TaskResult(
            Decision.ALLOW,
            task_id,
            "Scheduled action executed.",
            executed=True,
            value=value,
        )

    def _advance(self, record: _TaskRecord, now: datetime) -> None:
        record.runs_completed += 1
        record.pending_token = None

        task = record.task
        if (
            task.interval_seconds is None
            or record.runs_completed >= task.max_runs
        ):
            self._tasks.pop(task.task_id, None)
            return

        record.task = BackgroundTask(
            task_id=task.task_id,
            action=task.action,
            run_at=now + timedelta(seconds=task.interval_seconds),
            interval_seconds=task.interval_seconds,
            max_runs=task.max_runs,
        )

    @classmethod
    def _validate_schedule(
        cls,
        action: Action,
        callback: Callable[[], Any],
        run_at: datetime,
        interval_seconds: float | None,
        max_runs: int,
    ) -> None:
        if not isinstance(action, Action):
            raise TypeError("action must be an Action.")
        if not callable(callback):
            raise TypeError("callback must be callable.")

        cls._validate_datetime(run_at, "run_at")

        if interval_seconds is not None:
            if (
                not isinstance(interval_seconds, (int, float))
                or isinstance(interval_seconds, bool)
                or interval_seconds <= 0
            ):
                raise ValueError("interval_seconds must be a positive number.")

        if (
            not isinstance(max_runs, int)
            or isinstance(max_runs, bool)
            or max_runs < 1
        ):
            raise ValueError("max_runs must be a positive integer.")

        if interval_seconds is None and max_runs != 1:
            raise ValueError(
                "max_runs greater than one requires a recurring interval."
            )

    @staticmethod
    def _validate_datetime(value: datetime, name: str) -> None:
        if not isinstance(value, datetime):
            raise TypeError(f"{name} must be a datetime.")

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(f"{name} must be timezone-aware.")
