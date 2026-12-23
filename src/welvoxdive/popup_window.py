"""Native desktop window for the WelvoxDive popup."""

from pathlib import Path
from typing import Callable, Protocol

from welvoxdive.popup_ui import get_popup_ui_file


class WindowBackend(Protocol):
    """Interface for a native window backend."""

    def create_window(
        self,
        title: str,
        url: str,
        width: int,
        height: int,
        resizable: bool,
        on_top: bool,
    ):
        ...

    def start(
        self,
        on_ready: Callable[[], None] | None = None,
    ) -> None:
        ...

    def show(self) -> None:
        ...

    def hide(self) -> None:
        ...

    def close(self) -> None:
        ...


class PyWebViewBackend:
    """Native desktop window implementation using pywebview."""

    def __init__(self) -> None:
        try:
            import webview
        except ImportError as exc:
            raise RuntimeError(
                "Native popup requires pywebview. "
                "Install the desktop dependencies."
            ) from exc

        self._webview = webview
        self._window = None

    def create_window(
        self,
        title: str,
        url: str,
        width: int,
        height: int,
        resizable: bool,
        on_top: bool,
    ):
        self._window = self._webview.create_window(
            title=title,
            url=url,
            width=width,
            height=height,
            resizable=resizable,
            on_top=on_top,
        )
        return self._window

    def start(
        self,
        on_ready: Callable[[], None] | None = None,
    ) -> None:
        if on_ready is None:
            self._webview.start()
        else:
            self._webview.start(func=on_ready)

    def show(self) -> None:
        if self._window is not None:
            self._window.show()

    def hide(self) -> None:
        if self._window is not None:
            self._window.hide()

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()
            self._window = None


class PopupWindow:
    """Manage the lifecycle and visibility of the native popup."""

    def __init__(
        self,
        title: str = "WelvoxDive",
        width: int = 654,
        height: int = 844,
        resizable: bool = False,
        on_top: bool = True,
        backend: WindowBackend | None = None,
    ) -> None:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Window title must not be empty.")

        if (
            isinstance(width, bool)
            or not isinstance(width, int)
            or width < 320
        ):
            raise ValueError(
                "Window width must be an integer of at least 320."
            )

        if (
            isinstance(height, bool)
            or not isinstance(height, int)
            or height < 480
        ):
            raise ValueError(
                "Window height must be an integer of at least 480."
            )

        if not isinstance(resizable, bool) or not isinstance(on_top, bool):
            raise TypeError("Window options must be boolean values.")

        self.title = title.strip()
        self.width = width
        self.height = height
        self.resizable = resizable
        self.on_top = on_top
        self.backend = backend or PyWebViewBackend()

        self._window = None
        self._opened = False
        self._visible = False
        self._closed = False

    @property
    def is_open(self) -> bool:
        """Return whether the native window has been opened."""
        return self._opened and not self._closed

    @property
    def is_visible(self) -> bool:
        """Return whether the popup is currently marked visible."""
        return self.is_open and self._visible

    @property
    def is_closed(self) -> bool:
        """Return whether the popup has been permanently closed."""
        return self._closed

    def open(
        self,
        on_ready: Callable[[], None] | None = None,
    ) -> None:
        """Create the window and start its GUI loop."""
        if self._closed:
            raise RuntimeError("A closed popup window cannot be reopened.")

        if on_ready is not None and not callable(on_ready):
            raise TypeError("on_ready must be callable.")

        if self._opened:
            return

        ui_file: Path = get_popup_ui_file()

        self._window = self.backend.create_window(
            title=self.title,
            url=ui_file.resolve().as_uri(),
            width=self.width,
            height=self.height,
            resizable=self.resizable,
            on_top=self.on_top,
        )

        # The native window is visible when first created.
        # Set state before starting the potentially blocking GUI loop.
        self._opened = True
        self._visible = True

        try:
            self.backend.start(on_ready=on_ready)
        except Exception:
            try:
                self.backend.close()
            finally:
                self._window = None
                self._opened = False
                self._visible = False
            raise

    def show(self) -> None:
        """Show the popup, without repeating an unnecessary show call."""
        if self._closed:
            raise RuntimeError("Cannot show a closed popup window.")

        if not self._opened:
            self.open()
            return

        if self._visible:
            return

        self.backend.show()
        self._visible = True

    def hide(self) -> None:
        """Hide the popup, without repeating an unnecessary hide call."""
        if not self.is_visible:
            return

        self.backend.hide()
        self._visible = False

    def close(self) -> None:
        """Permanently close the native popup."""
        if self._closed:
            return

        try:
            if self._opened:
                self.backend.close()
        finally:
            self._window = None
            self._opened = False
            self._visible = False
            self._closed = True
