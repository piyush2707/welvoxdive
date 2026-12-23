
"""Tamper-evident action history for WelvoxDive.

Each record is linked to the previous record using SHA-256.
The history can detect modification, deletion, and reordering
of records within the recorded chain.

This is an integrity mechanism, not a digital signature or
protection against an attacker who can rewrite the entire chain.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from .actions import Action


class HistoryEvent(str, Enum):
    PERMISSION_CHECK = "permission_check"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


@dataclass(frozen=True)
class ActionHistoryEntry:
    """One immutable event in the action history."""

    sequence: int
    timestamp: datetime
    event: HistoryEvent
    action_kind: str
    description: str
    decision: str | None
    reason: str
    previous_hash: str
    entry_hash: str


class ActionHistory:
    """Append-only, hash-chained action history."""

    GENESIS_HASH = "0" * 64

    _DECISIONS = frozenset({"allow", "ask", "deny"})

    def __init__(self) -> None:
        self._entries: list[ActionHistoryEntry] = []

    @property
    def entries(self) -> tuple[ActionHistoryEntry, ...]:
        """Return an immutable snapshot of recorded entries."""
        return tuple(self._entries)

    @property
    def latest_hash(self) -> str:
        """Return the latest chain hash, or the genesis hash."""
        if not self._entries:
            return self.GENESIS_HASH
        return self._entries[-1].entry_hash

    def record(
        self,
        action: Action,
        event: HistoryEvent | str,
        reason: str,
        *,
        decision: str | None = None,
    ) -> ActionHistoryEntry:
        """Append a new event and link it to the previous record."""
        if not isinstance(action, Action):
            raise TypeError("action must be an Action.")

        try:
            event = HistoryEvent(event)
        except (TypeError, ValueError):
            raise ValueError("Unsupported history event.") from None

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a non-empty string.")

        if decision is not None:
            if decision not in self._DECISIONS:
                raise ValueError("decision must be allow, ask, deny, or None.")

        if event is HistoryEvent.PERMISSION_CHECK and decision is None:
            raise ValueError("A permission check must include its decision.")

        sequence = len(self._entries) + 1
        timestamp = datetime.now(timezone.utc)
        previous_hash = self.latest_hash

        values = {
            "sequence": sequence,
            "timestamp": timestamp.isoformat(),
            "event": event.value,
            "action_kind": action.kind.value,
            "description": action.description,
            "decision": decision,
            "reason": reason,
            "previous_hash": previous_hash,
        }

        entry_hash = self._calculate_hash(values)

        entry = ActionHistoryEntry(
            sequence=sequence,
            timestamp=timestamp,
            event=event,
            action_kind=action.kind.value,
            description=action.description,
            decision=decision,
            reason=reason,
            previous_hash=previous_hash,
            entry_hash=entry_hash,
        )

        self._entries.append(entry)
        return entry

    def verify(self) -> bool:
        """Verify sequence, previous hashes, and every record hash."""
        previous_hash = self.GENESIS_HASH

        for expected_sequence, entry in enumerate(self._entries, start=1):
            if entry.sequence != expected_sequence:
                return False

            if entry.previous_hash != previous_hash:
                return False

            if entry.timestamp.tzinfo is None:
                return False

            values = {
                "sequence": entry.sequence,
                "timestamp": entry.timestamp.isoformat(),
                "event": entry.event.value,
                "action_kind": entry.action_kind,
                "description": entry.description,
                "decision": entry.decision,
                "reason": entry.reason,
                "previous_hash": entry.previous_hash,
            }

            expected_hash = self._calculate_hash(values)

            if entry.entry_hash != expected_hash:
                return False

            previous_hash = entry.entry_hash

        return True

    @staticmethod
    def _calculate_hash(values: dict) -> str:
        """Calculate a deterministic SHA-256 hash for a record."""
        serialized = json.dumps(
            values,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
