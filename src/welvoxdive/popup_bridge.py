
"""Safe communication bridge between the popup UI and desktop runtime."""

from __future__ import annotations

from welvoxdive.desktop_runtime import DesktopRuntime


class PopupBridge:
    """Expose a limited, read-only runtime interface to the popup."""

    def __init__(self, runtime: DesktopRuntime) -> None:
        if not isinstance(runtime, DesktopRuntime):
            raise TypeError("runtime must be a DesktopRuntime.")

        self._runtime = runtime

    def get_status(self) -> dict[str, object]:
        """Return a serializable snapshot of desktop runtime status."""
        snapshot = self._runtime.snapshot()

        return {
            "state": snapshot.state.value,
            "supported": snapshot.platform.is_supported,
            "capabilities": list(snapshot.capabilities),
        }
