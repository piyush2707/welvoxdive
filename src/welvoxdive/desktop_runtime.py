
"""Lifecycle foundation for the WelvoxDive desktop runtime.

This module deliberately does not perform desktop input, screen capture,
application launching, or other operating-system actions. Those capabilities
will be supplied by separately permission-checked adapters.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .desktop_platform import PlatformInfo, detect_platform


class RuntimeState(str, Enum):
    """Lifecycle states for one desktop runtime instance."""

    STOPPED = "stopped"
    RUNNING = "running"
    CLOSED = "closed"


@dataclass(frozen=True)
class RuntimeSnapshot:
    """Immutable, read-only view of the runtime's current state."""

    state: RuntimeState
    platform: PlatformInfo
    capabilities: tuple[str, ...]


class DesktopRuntime:
    """Manage runtime readiness without performing desktop actions."""

    def __init__(self, platform_info: PlatformInfo | None = None) -> None:
        self._platform = platform_info or detect_platform()
        self._state = RuntimeState.STOPPED
        self._capabilities: set[str] = set()

    @property
    def state(self) -> RuntimeState:
        return self._state

    @property
    def platform(self) -> PlatformInfo:
        return self._platform

    def start(self) -> RuntimeSnapshot:
        """Mark the runtime ready on a recognized desktop platform."""
        if self._state is RuntimeState.CLOSED:
            raise RuntimeError("A closed desktop runtime cannot be restarted.")
        if not self._platform.is_supported:
            raise RuntimeError("This operating system is not supported.")
        self._state = RuntimeState.RUNNING
        return self.snapshot()

    def stop(self) -> RuntimeSnapshot:
        """Stop the runtime while allowing it to be started again."""
        if self._state is RuntimeState.CLOSED:
            return self.snapshot()
        self._state = RuntimeState.STOPPED
        return self.snapshot()

    def close(self) -> RuntimeSnapshot:
        """Permanently close this runtime instance."""
        self._state = RuntimeState.CLOSED
        self._capabilities.clear()
        return self.snapshot()

    def register_capability(self, name: str) -> RuntimeSnapshot:
        """Register an adapter capability while the runtime is running."""
        if self._state is not RuntimeState.RUNNING:
            raise RuntimeError("The desktop runtime must be running first.")

        normalized = name.strip() if isinstance(name, str) else ""

        if not normalized:
            raise ValueError("Capability name must be a non-empty string.")

        self._capabilities.add(normalized)
        return self.snapshot()

    def snapshot(self) -> RuntimeSnapshot:
        """Return a stable snapshot suitable for status displays and logs."""
        return RuntimeSnapshot(
            state=self._state,
            platform=self._platform,
            capabilities=tuple(sorted(self._capabilities)),
        )
