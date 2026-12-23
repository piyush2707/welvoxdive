
"""Privacy-conscious, bounded persistent action history for WelvoxDive."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .engine import RunResult, RunState
from .providers.base import StepOutcome


MAX_LOG_BYTES = 5_000_000
MAX_LOG_ENTRIES = 1000
DEFAULT_READ_LIMIT = 100


class ActionLogError(Exception):
    """The action log could not be read or updated safely."""


@dataclass(frozen=True)
class LoggedStep:
    index: int
    tool: str
    outcome: str


@dataclass(frozen=True)
class LoggedRun:
    created_at: str
    state: str
    steps: tuple[LoggedStep, ...]


class ActionLog:
    """Append and inspect a bounded JSONL history of agent runs."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).expanduser()

        if not str(path).strip():
            raise ValueError("An action log path is required.")

    def append(self, result: RunResult) -> LoggedRun:
        """Save a run without storing sensitive task payloads."""
        if not isinstance(result, RunResult):
            raise TypeError("result must be a RunResult.")

        self._check_path()
        existing = self._read_all()

        if len(existing) >= MAX_LOG_ENTRIES:
            raise ActionLogError(
                "Action log entry limit reached. Archive the log before adding more."
            )

        steps = tuple(
            LoggedStep(
                index=index,
                tool=step.call.tool,
                outcome=step.outcome.value,
            )
            for index, step in enumerate(result.steps, start=1)
        )

        entry = LoggedRun(
            created_at=datetime.now(timezone.utc).isoformat(),
            state=result.state.value,
            steps=steps,
        )

        payload = self._encode(entry)
        current_size = self.path.stat().st_size if self.path.exists() else 0

        if current_size + len(payload) > MAX_LOG_BYTES:
            raise ActionLogError(
                "Action log size limit reached. Archive the log before adding more."
            )

        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("ab") as handle:
                handle.write(payload)
        except OSError as exc:
            raise ActionLogError("Could not save the action log.") from exc

        return entry

    def read(self, limit: int = DEFAULT_READ_LIMIT) -> tuple[LoggedRun, ...]:
        """Return the newest entries, with a bounded read size."""
        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or not 1 <= limit <= MAX_LOG_ENTRIES
        ):
            raise ValueError(
                f"limit must be between 1 and {MAX_LOG_ENTRIES}."
            )

        return tuple(self._read_all()[-limit:])

    def render(self, limit: int = DEFAULT_READ_LIMIT) -> str:
        """Render recent history as plain text."""
        entries = self.read(limit)

        lines = [
            "WelvoxDive Action History",
            "=========================",
            f"Runs shown: {len(entries)}",
            "",
        ]

        if not entries:
            lines.append("(no saved runs)")
            return "\n".join(lines)

        for run_number, entry in enumerate(entries, start=1):
            lines.append(f"Run {run_number}")
            lines.append(f"  Time: {entry.created_at}")
            lines.append(f"  State: {entry.state}")

            if not entry.steps:
                lines.append("  Steps: (none)")
            else:
                lines.append("  Steps:")
                for step in entry.steps:
                    lines.append(
                        f"    {step.index}. {step.tool} -> {step.outcome}"
                    )

            lines.append("")

        return "\n".join(lines).rstrip()

    def _check_path(self) -> None:
        if self.path.is_symlink():
            raise ActionLogError(
                "Symbolic link action log paths are not allowed."
            )

        if self.path.exists() and not self.path.is_file():
            raise ActionLogError(
                "Action log path must be a regular file."
            )

    def _read_all(self) -> list[LoggedRun]:
        self._check_path()

        if not self.path.exists():
            return []

        try:
            size = self.path.stat().st_size

            if size > MAX_LOG_BYTES:
                raise ActionLogError(
                    "Action log exceeds the configured size limit."
                )

            raw = self.path.read_bytes()
        except ActionLogError:
            raise
        except OSError as exc:
            raise ActionLogError("Could not read the action log.") from exc

        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ActionLogError(
                "Action log is not valid UTF-8."
            ) from exc

        if not content:
            return []

        lines = content.splitlines()

        if len(lines) > MAX_LOG_ENTRIES:
            raise ActionLogError(
                "Action log exceeds the entry limit."
            )

        entries: list[LoggedRun] = []

        for line_number, line in enumerate(lines, start=1):
            try:
                data = json.loads(
                    line,
                    object_pairs_hook=self._reject_duplicate_keys,
                )
                entries.append(self._decode_entry(data))
            except (ValueError, TypeError, KeyError) as exc:
                raise ActionLogError(
                    f"Invalid action log entry on line {line_number}."
                ) from exc

        return entries

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict:
        """Reject JSON objects containing duplicate property names."""
        result = {}

        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON property.")
            result[key] = value

        return result

    @staticmethod
    def _encode(entry: LoggedRun) -> bytes:
        data = {
            "version": 1,
            "created_at": entry.created_at,
            "state": entry.state,
            "steps": [
                {
                    "index": step.index,
                    "tool": step.tool,
                    "outcome": step.outcome,
                }
                for step in entry.steps
            ],
        }

        return (
            json.dumps(
                data,
                ensure_ascii=False,
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")

    @staticmethod
    def _decode_entry(data: Any) -> LoggedRun:
        """Validate the complete persisted entry before accepting it."""
        if not isinstance(data, dict):
            raise ValueError("Entry must be an object.")

        if set(data) != {
            "version",
            "created_at",
            "state",
            "steps",
        }:
            raise ValueError("Unexpected or missing entry properties.")

        version = data["version"]

        if (
            not isinstance(version, int)
            or isinstance(version, bool)
            or version != 1
        ):
            raise ValueError("Unsupported log entry version.")

        created_at = data["created_at"]
        state = data["state"]
        raw_steps = data["steps"]

        if not isinstance(created_at, str) or not created_at:
            raise ValueError("Invalid timestamp.")

        try:
            timestamp = datetime.fromisoformat(created_at)
        except ValueError as exc:
            raise ValueError("Invalid timestamp.") from exc

        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone.")

        valid_states = {item.value for item in RunState}

        if not isinstance(state, str) or state not in valid_states:
            raise ValueError("Invalid run state.")

        if not isinstance(raw_steps, list):
            raise ValueError("Invalid steps.")

        steps: list[LoggedStep] = []
        valid_outcomes = {item.value for item in StepOutcome}

        for expected_index, raw_step in enumerate(raw_steps, start=1):
            if not isinstance(raw_step, dict):
                raise ValueError("Invalid step.")

            if set(raw_step) != {"index", "tool", "outcome"}:
                raise ValueError("Unexpected or missing step properties.")

            index = raw_step["index"]
            tool = raw_step["tool"]
            outcome = raw_step["outcome"]

            if (
                not isinstance(index, int)
                or isinstance(index, bool)
                or index != expected_index
            ):
                raise ValueError("Invalid step index.")

            if (
                not isinstance(tool, str)
                or not tool.strip()
                or any(ord(char) < 32 for char in tool)
            ):
                raise ValueError("Invalid tool name.")

            if (
                not isinstance(outcome, str)
                or outcome not in valid_outcomes
            ):
                raise ValueError("Invalid step outcome.")

            steps.append(
                LoggedStep(
                    index=index,
                    tool=tool,
                    outcome=outcome,
                )
            )

        return LoggedRun(
            created_at=created_at,
            state=state,
            steps=tuple(steps),
        )
