"""Connect the floating popup to the WelvoxDive desktop runtime."""

from __future__ import annotations

from welvoxdive.desktop_runtime import DesktopRuntime
from welvoxdive.popup_application import PopupApplication


class DesktopPopup:
    """Coordinate desktop runtime and floating popup lifecycles."""

    def __init__(
        self,
        runtime: DesktopRuntime | None = None,
        popup: PopupApplication | None = None,
    ) -> None:
        self.runtime = runtime or DesktopRuntime()
        self.popup = popup or PopupApplication()
        self._started = False
        self._closed = False

    @property
    def started(self) -> bool:
        return self._started and not self._closed

    def start(self) -> None:
        """Start the desktop runtime, then launch the floating popup."""
        if self._closed:
            raise RuntimeError(
                "A closed desktop popup cannot be restarted."
            )

        if self._started:
            return

        self.runtime.start()

        try:
            self.popup.start()
        except Exception:
            self.runtime.stop()
            raise

        self._started = True

    def show(self) -> None:
        """Show the popup."""
        if self._closed:
            raise RuntimeError("Cannot show a closed desktop popup.")

        if not self._started:
            self.start()
            return

        self.popup.show()

    def hide(self) -> None:
        """Hide the popup without stopping the desktop runtime."""
        if self._started and not self._closed:
            self.popup.hide()

    def close(self) -> None:
        """Stop the popup and permanently close the runtime."""
        if self._closed:
            return

        try:
            self.popup.close()
        finally:
            self.runtime.close()
            self._started = False
            self._closed = True
