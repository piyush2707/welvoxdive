"""Permission-controlled, read-only system monitoring.

This module defines the monitoring data contract and adapter.
It does not collect operating-system metrics itself.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from .actions import Action, ActionKind
from .desktop_runtime import DesktopRuntime, RuntimeState
from .permissions import Decision, PermissionPolicy, Verdict


@dataclass(frozen=True)
class SystemSnapshot:
    """Validated snapshot of basic system resource usage."""

    cpu_percent: Optional[float] = None
    memory_percent: Optional[float] = None
    disk_percent: Optional[float] = None
    process_count: Optional[int] = None
    captured_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        for name in ("cpu_percent", "memory_percent", "disk_percent"):
            value = getattr(self, name)

            if value is None:
                continue

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 100
            ):
                raise ValueError(f"{name} must be between 0 and 100.")

        if self.process_count is not None:
            if (
                isinstance(self.process_count, bool)
                or not isinstance(self.process_count, int)
                or self.process_count < 0
            ):
                raise ValueError("process_count must be a non-negative integer.")

        if not isinstance(self.captured_at, datetime):
            raise TypeError("captured_at must be a datetime.")

        if self.captured_at.tzinfo is None:
            raise ValueError("captured_at must include timezone information.")


@dataclass(frozen=True)
class SystemMonitoringResult:
    """Permission decision and optional system snapshot."""

    verdict: Verdict
    snapshot: Optional[SystemSnapshot] = None

    @property
    def collected(self) -> bool:
        return (
            self.verdict.decision is Decision.ALLOW
            and self.snapshot is not None
        )


class SystemMonitoringAdapter(ABC):
    """Read system metrics only after permission and runtime checks."""

    def __init__(
        self,
        runtime: DesktopRuntime,
        policy: PermissionPolicy,
    ) -> None:
        if not isinstance(runtime, DesktopRuntime):
            raise TypeError("runtime must be a DesktopRuntime.")

        if not isinstance(policy, PermissionPolicy):
            raise TypeError("policy must be a PermissionPolicy.")

        self._runtime = runtime
        self._policy = policy

    def read(self) -> SystemMonitoringResult:
        """Request and, when allowed, collect a read-only snapshot."""

        if self._runtime.state is not RuntimeState.RUNNING:
            raise RuntimeError("The desktop runtime must be running.")

        verdict = self._policy.check(
            Action(
                ActionKind.READ_SYSTEM_STATUS,
                "Read system resource status.",
            )
        )

        if verdict.decision is not Decision.ALLOW:
            return SystemMonitoringResult(verdict=verdict)

        snapshot = self._read_system_snapshot()

        if not isinstance(snapshot, SystemSnapshot):
            raise TypeError("_read_system_snapshot must return SystemSnapshot.")

        return SystemMonitoringResult(
            verdict=verdict,
            snapshot=snapshot,
        )

    @abstractmethod
    def _read_system_snapshot(self) -> SystemSnapshot:
        """Collect metrics using a future platform-specific implementation."""
