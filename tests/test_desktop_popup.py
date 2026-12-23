
import pytest

from welvoxdive.desktop_popup import DesktopPopup
from welvoxdive.desktop_runtime import (
    DesktopRuntime,
    RuntimeState,
)
from welvoxdive.popup_application import PopupApplication
from welvoxdive.popup_window import PopupWindow


class FakeRuntime:
    def __init__(self):
        self.started = 0
        self.stopped = 0
        self.closed = 0
        self.fail_start = False
        self.state = RuntimeState.STOPPED

    def start(self):
        self.started += 1
        if self.fail_start:
            raise RuntimeError("Runtime startup failed.")
        self.state = RuntimeState.RUNNING

    def stop(self):
        self.stopped += 1
        self.state = RuntimeState.STOPPED

    def close(self):
        self.closed += 1
        self.state = RuntimeState.CLOSED


class FakeWindowBackend:
    def __init__(self):
        self.created = 0
        self.started = 0
        self.shown = 0
        self.hidden = 0
        self.closed = 0
        self.on_ready = None

    def create_window(self, **kwargs):
        self.created += 1
        return kwargs

    def start(self, on_ready=None):
        self.started += 1
        self.on_ready = on_ready

    def show(self):
        self.shown += 1

    def hide(self):
        self.hidden += 1

    def close(self):
        self.closed += 1


class FakeShortcutBackend:
    def __init__(self):
        self.started = 0
        self.stopped = 0

    def start(self, shortcut, callback):
        self.started += 1

    def stop(self):
        self.stopped += 1


@pytest.fixture
def desktop_parts():
    runtime = FakeRuntime()
    window_backend = FakeWindowBackend()
    shortcut_backend = FakeShortcutBackend()

    popup_window = PopupWindow(backend=window_backend)

    from welvoxdive.shortcut import PopupShortcutController

    shortcut = PopupShortcutController(
        on_trigger=lambda: None,
        backend=shortcut_backend,
    )

    application = PopupApplication(
        popup=popup_window,
        shortcut=shortcut,
    )

    desktop = DesktopPopup(
        runtime=runtime,
        popup=application,
    )

    return (
        desktop,
        runtime,
        window_backend,
        shortcut_backend,
    )


def test_start_starts_runtime_and_popup(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()

    assert desktop.started is True
    assert runtime.started == 1
    assert window.started == 1


def test_start_is_idempotent(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    desktop.start()

    assert runtime.started == 1
    assert window.started == 1


def test_runtime_starts_before_popup(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()

    assert runtime.state is RuntimeState.RUNNING
    assert window.created == 1


def test_show_starts_desktop_when_needed(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.show()

    assert desktop.started is True
    assert runtime.started == 1
    assert window.started == 1


def test_hide_does_not_stop_runtime(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    desktop.hide()

    assert runtime.stopped == 0
    assert window.hidden == 1


def test_show_restores_hidden_popup(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    desktop.hide()
    desktop.show()

    assert window.hidden == 1
    assert window.shown == 1


def test_close_closes_popup_and_runtime(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    window.on_ready()
    desktop.close()

    assert desktop.started is False
    assert window.closed == 1
    assert shortcut.stopped == 1
    assert runtime.closed == 1


def test_close_is_idempotent(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    desktop.close()
    desktop.close()

    assert runtime.closed == 1
    assert window.closed == 1


def test_runtime_failure_prevents_popup_start(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts
    runtime.fail_start = True

    with pytest.raises(RuntimeError, match="Runtime startup failed"):
        desktop.start()

    assert desktop.started is False
    assert window.started == 0


def test_popup_failure_stops_runtime():
    class FailingApplication:
        def start(self):
            raise RuntimeError("Popup startup failed.")

        def show(self):
            pass

        def hide(self):
            pass

        def close(self):
            pass

    runtime = FakeRuntime()
    desktop = DesktopPopup(
        runtime=runtime,
        popup=FailingApplication(),
    )

    with pytest.raises(RuntimeError, match="Popup startup failed"):
        desktop.start()

    assert runtime.stopped == 1
    assert desktop.started is False


def test_closed_desktop_cannot_restart(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    desktop.close()

    with pytest.raises(RuntimeError):
        desktop.start()


def test_closed_desktop_cannot_show(desktop_parts):
    desktop, runtime, window, shortcut = desktop_parts

    desktop.start()
    desktop.close()

    with pytest.raises(RuntimeError):
        desktop.show()


def test_default_runtime_is_supported_type():
    desktop = DesktopPopup(popup=object())

    assert isinstance(desktop.runtime, DesktopRuntime)


def test_started_state_is_set_before_popup_launch():
    runtime = FakeRuntime()

    class ObservingPopup:
        desktop = None

        def start(self):
            assert self.desktop.started is True

        def show(self):
            pass

        def hide(self):
            pass

        def close(self):
            pass

    popup = ObservingPopup()
    desktop = DesktopPopup(
        runtime=runtime,
        popup=popup,
    )
    popup.desktop = desktop

    desktop.start()

    assert desktop.started is True
    assert runtime.state is RuntimeState.RUNNING
