
"""Connect the floating popup to the WelvoxDive desktop runtime."""

from __future__ import annotations

from welvoxdive.desktop_runtime import DesktopRuntime
from welvoxdive.popup_application import PopupApplication
from welvoxdive.popup_bridge import PopupBridge
from welvoxdive.popup_window import PopupWindow


class DesktopPopup:
    """Coordinate desktop runtime and floating popup lifecycles."""

    def __init__(
        self,
        runtime: DesktopRuntime | None = None,
        popup: PopupApplication | None = None,
    ) -> None:
        self.runtime = runtime or DesktopRuntime()

        self.bridge: PopupBridge | None = None

        if popup is not None:
            self.popup = popup
        elif isinstance(self.runtime, DesktopRuntime):
            self.bridge = PopupBridge(self.runtime)
            window = PopupWindow(js_api=self.bridge)
            self.popup = PopupApplication(popup=window)
        else:
            self.popup = PopupApplication()

        self._started = False
        self._closed = False

    @property
    def started(self) -> bool:
        """Return whether the desktop application is running."""
        return self._started and not self._closed

    def start(self) -> None:
        """Start the runtime and launch the floating popup."""
        if self._closed:
            raise RuntimeError(
                "A closed desktop popup cannot be restarted."
            )

        if self._started:
            return

        self.runtime.start()
        self._started = True

        try:
            self.popup.start()
        except Exception:
            self._started = False
            self.runtime.stop()
            raise

    def show(self) -> None:
        """Show the popup."""
        if self._closed:
            raise RuntimeError("Cannot show a closed desktop popup.")

        if not self._started:
            self.start()
            return

        self.popup.show()

    def hide(self) -> None:
        """Hide the popup without stopping the runtime."""
        if self.started:
            self.popup.hide()

    def close(self) -> None:
        """Permanently close the popup and desktop runtime."""
        if self._closed:
            return

        try:
            self.popup.close()
        finally:
            try:
                self.runtime.close()
            finally:
                self._started = False
                self._closed = True
