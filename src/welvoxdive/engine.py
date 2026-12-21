
"""The agent loop with permission checks and optional task verification."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from .actions import Action, ActionKind
from .permissions import Decision, PermissionPolicy
from .providers.base import (
    FinalAnswer,
    Provider,
    StepOutcome,
    StepRecord,
    ToolCall,
)
from .recovery import RecoveryPolicy
from .tools import ToolRegistry, UnknownToolError
from .verification import TaskVerifier, VerificationResult


class RunState(str, Enum):
    THINKING = "thinking"
    EXECUTING = "executing"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    COMPLETED = "completed"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass(frozen=True)
class Event:
    state: RunState
    message: str


@dataclass(frozen=True)
class RunResult:
    goal: str
    state: RunState
    message: str
    steps: tuple[StepRecord, ...]
    events: tuple[Event, ...]
    tainted: bool = False
    verification: Optional[VerificationResult] = None

    @property
    def ok(self) -> bool:
        return self.state is RunState.COMPLETED


ApprovalHandler = Callable[[Action], bool]
EventHandler = Callable[[Event], None]


class Agent:
    def __init__(
        self,
        provider: Provider,
        tools: ToolRegistry,
        policy: PermissionPolicy,
        *,
        approve: Optional[ApprovalHandler] = None,
        on_event: Optional[EventHandler] = None,
        max_steps: int = 20,
        verifier: Optional[TaskVerifier] = None,
        recovery_policy: Optional[RecoveryPolicy] = None,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1.")

        if recovery_policy is not None and not isinstance(
            recovery_policy, RecoveryPolicy
        ):
            raise TypeError("recovery_policy must be a RecoveryPolicy.")

        self._provider = provider
        self._tools = tools
        self._policy = policy
        self._approve = approve
        self._on_event = on_event
        self._max_steps = max_steps
        self._verifier = verifier
        self._recovery_policy = recovery_policy or RecoveryPolicy()
        self._stop = threading.Event()
        self._run_lock = threading.Lock()

    @property
    def stopped(self) -> bool:
        return self._stop.is_set() or self._policy.stopped

    def stop(self) -> None:
        """Stop the current task and deny further actions."""
        self._stop.set()
        self._policy.emergency_stop()

    def resume(self) -> None:
        """Allow new tasks after an emergency stop."""
        self._stop.clear()
        self._policy.resume()

    def run(self, goal: str) -> RunResult:
        if not goal.strip():
            raise ValueError("A task needs a goal.")

        if not self._run_lock.acquire(blocking=False):
            raise RuntimeError("A task is already running.")

        try:
            return self._run(goal)
        finally:
            self._run_lock.release()

    def _run(self, goal: str) -> RunResult:
        steps: list[StepRecord] = []
        events: list[Event] = []
        taint = {"on": False}

        def emit(state: RunState, message: str) -> None:
            event = Event(state, message)
            events.append(event)

            if self._on_event is not None:
                try:
                    self._on_event(event)
                except Exception:
                    pass

        def finish(
            state: RunState,
            message: str,
            verification: Optional[VerificationResult] = None,
        ) -> RunResult:
            emit(state, message)
            return RunResult(
                goal,
                state,
                message,
                tuple(steps),
                tuple(events),
                taint["on"],
                verification,
            )

        if self.stopped:
            return finish(
                RunState.STOPPED,
                "Stopped. Call resume() before starting a new task.",
            )

        for _ in range(self._max_steps):
            if self.stopped:
                return finish(RunState.STOPPED, "Stopped by the user.")

            emit(RunState.THINKING, "Working out the next step.")

            retries_used = 0

            while True:
                try:
                    reply = self._provider.next_step(
                        goal,
                        self._tools.specs(),
                        tuple(steps),
                    )
                    break
                except Exception as exc:
                    if not self._recovery_policy.should_retry(
                        exc,
                        retries_used,
                    ):
                        return finish(
                            RunState.ERROR,
                            f"The AI provider failed: {exc}",
                        )

                    retries_used += 1

                    if self.stopped:
                        return finish(
                            RunState.STOPPED,
                            "Stopped by the user.",
                        )

                    emit(
                        RunState.THINKING,
                        "Temporary provider failure; retrying "
                        f"({retries_used}/"
                        f"{self._recovery_policy.max_provider_retries}).",
                    )

            if self.stopped:
                return finish(RunState.STOPPED, "Stopped by the user.")

            if isinstance(reply, FinalAnswer):
                verdict = self._policy.check(
                    Action(ActionKind.ANSWER, "Reply to the user")
                )

                if verdict.decision is not Decision.ALLOW:
                    return finish(RunState.STOPPED, verdict.reason)

                if self._verifier is not None:
                    try:
                        verification = self._verifier.verify(
                            goal,
                            tuple(steps),
                        )
                    except Exception as exc:
                        return finish(
                            RunState.ERROR,
                            f"Task verification failed: {exc}",
                        )

                    if not verification.verified:
                        return finish(
                            RunState.ERROR,
                            verification.message,
                            verification,
                        )

                    return finish(
                        RunState.COMPLETED,
                        reply.text,
                        verification,
                    )

                return finish(RunState.COMPLETED, reply.text)

            if not isinstance(reply, ToolCall):
                return finish(
                    RunState.ERROR,
                    "The provider returned something that is neither "
                    "a tool call nor an answer.",
                )

            taint["on"] = self._do_step(
                reply,
                steps,
                emit,
                taint["on"],
            )

        return finish(
            RunState.ERROR,
            f"Gave up after {self._max_steps} steps without finishing.",
        )

    def _do_step(
        self,
        call: ToolCall,
        steps: list[StepRecord],
        emit,
        tainted: bool,
    ) -> bool:
        """Run one permitted tool call and return the updated taint state."""
        try:
            tool = self._tools.get(call.tool)
        except UnknownToolError as exc:
            steps.append(StepRecord(call, StepOutcome.FAILED, str(exc)))
            return tainted

        action = Action(
            kind=tool.kind,
            description=call.reason.strip() or f"Use the {tool.name} tool",
            params=dict(call.params),
            from_untrusted_content=call.from_untrusted_content,
            after_untrusted_content=tainted,
        )

        verdict = self._policy.check(action)

        if verdict.decision is Decision.DENY:
            outcome = (
                StepOutcome.STOPPED
                if self._policy.stopped
                else StepOutcome.DENIED
            )
            steps.append(StepRecord(call, outcome, verdict.reason))
            return tainted

        if verdict.decision is Decision.ASK:
            emit(RunState.WAITING_FOR_APPROVAL, action.description)

            if not self._ask_user(action):
                outcome = (
                    StepOutcome.STOPPED
                    if self.stopped
                    else StepOutcome.DECLINED
                )
                message = (
                    "Stopped by the user."
                    if self.stopped
                    else "The user declined this step."
                )
                steps.append(StepRecord(call, outcome, message))
                return tainted

        emit(RunState.EXECUTING, action.description)

        try:
            output = tool.run(dict(call.params))
        except Exception as exc:
            steps.append(
                StepRecord(
                    call,
                    StepOutcome.FAILED,
                    str(exc) or type(exc).__name__,
                )
            )
        else:
            steps.append(
                StepRecord(call, StepOutcome.DONE, str(output))
            )

        return tainted or tool.output_is_untrusted

    def _ask_user(self, action: Action) -> bool:
        if self._approve is None:
            return False

        try:
            approved = bool(self._approve(action))
        except Exception:
            return False

        return approved and not self.stopped
