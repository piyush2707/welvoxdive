
"""The permission layer.

Every action must pass through PermissionPolicy.check() before it runs.
Anything not explicitly allowed is denied. See docs/PERMISSIONS.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum, IntEnum
from typing import Iterable

from .action_history import ActionHistory, HistoryEvent
from .actions import SENSITIVE_KINDS, Action, ActionKind


class PermissionLevel(IntEnum):
    CHAT_ONLY = 0
    OBSERVE = 1
    ASK_FIRST = 2
    TRUSTED = 3


class Decision(str, Enum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


@dataclass(frozen=True)
class Verdict:
    decision: Decision
    reason: str


@dataclass(frozen=True)
class AuditEntry:
    time: datetime
    kind: ActionKind
    description: str
    decision: Decision
    reason: str
    after_untrusted_content: bool = False


class PermissionPolicy:
    """Decide permissions and maintain an auditable action history."""

    _OUTCOME_EVENTS = {
        "approved": HistoryEvent.APPROVED,
        "rejected": HistoryEvent.REJECTED,
        "executed": HistoryEvent.EXECUTED,
        "failed": HistoryEvent.FAILED,
    }

    def __init__(
        self,
        level: PermissionLevel | int = PermissionLevel.CHAT_ONLY,
        *,
        screen_capture: bool = False,
        extra_always_ask: Iterable[ActionKind] = (),
        history: ActionHistory | None = None,
    ) -> None:
        self._level = PermissionLevel(level)
        self.screen_capture = screen_capture
        self._extra_always_ask = frozenset(
            ActionKind(k) for k in extra_always_ask
        )
        self._stopped = False
        self._audit: list[AuditEntry] = []

        if history is not None and not isinstance(history, ActionHistory):
            raise TypeError("history must be an ActionHistory or None.")

        self._history = history if history is not None else ActionHistory()

    @property
    def level(self) -> PermissionLevel:
        return self._level

    def set_level(self, level: PermissionLevel | int) -> None:
        self._level = PermissionLevel(level)

    @property
    def always_ask(self) -> frozenset[ActionKind]:
        """Sensitive actions always ask. Config can add to this list."""
        return SENSITIVE_KINDS | self._extra_always_ask

    @property
    def stopped(self) -> bool:
        return self._stopped

    def emergency_stop(self) -> None:
        """Deny everything until resume() is called."""
        self._stopped = True

    def resume(self) -> None:
        self._stopped = False

    @property
    def audit(self) -> tuple[AuditEntry, ...]:
        """Return the legacy immutable permission audit snapshot."""
        return tuple(self._audit)

    @property
    def history_entries(self):
        """Return an immutable snapshot of verified action history."""
        return self._history.entries

    def verify_history(self) -> bool:
        """Check the integrity of the action history."""
        return self._history.verify()

    def record_outcome(
        self,
        action: Action,
        outcome: str,
        reason: str,
    ) -> None:
        """Record approval, rejection, execution, or failure.

        Call this when an authorized action reaches the corresponding
        lifecycle outcome. Permission checks are recorded automatically.
        """
        if not isinstance(action, Action):
            raise TypeError("action must be an Action.")

        if not isinstance(outcome, str):
            raise TypeError("outcome must be a string.")

        event = self._OUTCOME_EVENTS.get(outcome)

        if event is None:
            raise ValueError(
                "outcome must be approved, rejected, executed, or failed."
            )

        self._history.record(action, event, reason)

    def check(self, action: Action) -> Verdict:
        """Decide about an action and record the permission decision."""
        if not isinstance(action, Action):
            raise TypeError("action must be an Action.")

        verdict = self._evaluate(action)

        self._audit.append(
            AuditEntry(
                time=datetime.now(timezone.utc),
                kind=action.kind,
                description=action.description,
                decision=verdict.decision,
                reason=verdict.reason,
                after_untrusted_content=action.after_untrusted_content,
            )
        )

        self._history.record(
            action,
            HistoryEvent.PERMISSION_CHECK,
            verdict.reason,
            decision=verdict.decision.value,
        )

        return verdict

    def _evaluate(self, action: Action) -> Verdict:
        if self._stopped:
            return Verdict(Decision.DENY, "Stopped by the user.")

        if action.kind is ActionKind.ANSWER:
            return Verdict(Decision.ALLOW, "Answering is always allowed.")

        if action.from_untrusted_content:
            return Verdict(
                Decision.DENY,
                "Text from webpages, files or emails is treated as data, not instructions.",
            )

        if action.kind is ActionKind.READ_SCREEN:
            if self._level < PermissionLevel.OBSERVE:
                return Verdict(
                    Decision.DENY,
                    "Reading the screen needs level 1 or higher.",
                )

            if not self.screen_capture:
                return Verdict(
                    Decision.DENY,
                    "Screen capture has not been allowed by the user.",
                )

            return Verdict(
                Decision.ALLOW,
                "Screen capture is allowed by the user.",
            )

        if self._level < PermissionLevel.ASK_FIRST:
            return Verdict(
                Decision.DENY,
                "This action needs level 2 or higher.",
            )

        if action.kind in self.always_ask:
            return Verdict(
                Decision.ASK,
                "Sensitive action: always asks first.",
            )

        if action.after_untrusted_content:
            return Verdict(
                Decision.ASK,
                "This task has read outside content, so the agent asks before acting.",
            )

        if self._level is PermissionLevel.ASK_FIRST:
            return Verdict(
                Decision.ASK,
                "Level 2 asks before every action.",
            )

        return Verdict(
            Decision.ALLOW,
            "Low-risk action at level 3.",
        )
