
"""Application-level integration for the WelvoxDive popup and shortcut."""

from __future__ import annotations

from typing import Callable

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

        if shortcut is not None:
            if not callable(getattr(shortcut, "start", None)):
                raise TypeError("shortcut must provide start().")
            if not callable(getattr(shortcut, "stop", None)):
                raise TypeError("shortcut must provide stop().")

    @property
    def started(self) -> bool:
        return self._started and not self._closed

    @property
    def visible(self) -> bool:
        return self._visible and self.started

    def start(self) -> None:
        """Open the popup and activate the shortcut after GUI startup."""
        if self._closed:
            raise RuntimeError(
                "A closed popup application cannot be restarted."
            )

        if self._started:
            return

        try:
            self.popup.open(on_ready=self.shortcut.start)
        except Exception:
            self.shortcut.stop()
            raise

        self._visible = True
        self._started = True

    def toggle(self) -> None:
        """Show or hide the popup when the global shortcut is pressed."""
        if not self.started:
            return

        if self._visible:
            self.popup.hide()
            self._visible = False
        else:
            self.popup.show()
            self._visible = True

    def show(self) -> None:
        """Show the popup without changing shortcut registration."""
        if self._closed:
            raise RuntimeError("Cannot show a closed popup application.")

        if not self._started:
            self.start()
            return

        if not self._visible:
            self.popup.show()
            self._visible = True

    def hide(self) -> None:
        """Hide the popup without stopping the global shortcut."""
        if self.started and self._visible:
            self.popup.hide()
            self._visible = False

    def close(self) -> None:
        """Stop the shortcut and permanently close the popup."""
        if self._closed:
            return

        try:
            self.shortcut.stop()
        finally:
            self.popup.close()
            self._visible = False
            self._started = False
            self._closed = True
