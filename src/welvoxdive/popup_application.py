"""Application-level integration for the WelvoxDive popup and shortcut."""

from __future__ import annotations

from welvoxdive.popup_window import PopupWindow
from welvoxdive.shortcut import PopupShortcutController


class PopupApplication:
    """Coordinate the popup window and its global keyboard shortcut."""

    def __init__(
        self,
        popup: PopupWindow | None = None,
        shortcut: PopupShortcutController | None = None,
    ) -> None:
        self.popup = popup or PopupWindow()

        if not isinstance(self.popup, PopupWindow):
            raise TypeError("popup must be a PopupWindow.")

        if shortcut is not None and not isinstance(
            shortcut,
            PopupShortcutController,
        ):
            raise TypeError(
                "shortcut must be a PopupShortcutController."
            )

        self._visible = False
        self._started = False
        self._closed = False

        self.shortcut = shortcut or PopupShortcutController(
            on_trigger=self.toggle
        )

    @property
    def started(self) -> bool:
        """Return whether the application has started."""
        return self._started and not self._closed

    @property
    def visible(self) -> bool:
        """Return whether the application considers its popup visible."""
        return self._visible and self.started

    @property
    def closed(self) -> bool:
        """Return whether the application has been permanently closed."""
        return self._closed

    def start(self) -> None:
        """Open the popup and activate the shortcut after GUI startup."""
        if self._closed:
            raise RuntimeError(
                "A closed popup application cannot be restarted."
            )

        if self._started:
            return

        # Set state before opening because the native GUI loop can block.
        self._started = True
        self._visible = True

        try:
            self.popup.open(on_ready=self.shortcut.start)
        except Exception:
            self._started = False
            self._visible = False

            try:
                self.shortcut.stop()
            finally:
                raise

    def toggle(self) -> None:
        """Toggle popup visibility when the global shortcut is pressed."""
        if not self.started:
            return

        if self.visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        """Show the popup without changing shortcut registration."""
        if self._closed:
            raise RuntimeError("Cannot show a closed popup application.")

        if not self._started:
            self.start()
            return

        if self._visible:
            return

        self.popup.show()
        self._visible = True

    def hide(self) -> None:
        """Hide the popup without stopping the global shortcut."""
        if not self.started or not self._visible:
            return

        self.popup.hide()
        self._visible = False

    def close(self) -> None:
        """Stop the shortcut and permanently close the popup."""
        if self._closed:
            return

        try:
            self.shortcut.stop()
        finally:
            try:
                self.popup.close()
            finally:
                self._visible = False
                self._started = False
                self._closed = True
