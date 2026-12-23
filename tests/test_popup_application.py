import pytest

from welvoxdive.popup_application import PopupApplication
from welvoxdive.popup_window import PopupWindow
from welvoxdive.shortcut import PopupShortcutController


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
        self.callback = None
        self.started = 0
        self.stopped = 0

    def start(self, shortcut, callback):
        self.callback = callback
        self.started += 1

    def stop(self):
        self.stopped += 1


@pytest.fixture
def application_parts():
    window_backend = FakeWindowBackend()
    shortcut_backend = FakeShortcutBackend()

    popup = PopupWindow(backend=window_backend)
    app = PopupApplication(popup=popup)

    app.shortcut = PopupShortcutController(
        on_trigger=app.toggle,
        backend=shortcut_backend,
    )

    return app, window_backend, shortcut_backend


def test_application_starts_popup(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()

    assert app.started is True
    assert app.visible is True
    assert window_backend.created == 1
    assert window_backend.started == 1
    assert shortcut_backend.started == 0


def test_shortcut_starts_after_window_ready(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()

    assert callable(window_backend.on_ready)
    assert shortcut_backend.started == 0

    window_backend.on_ready()

    assert shortcut_backend.started == 1
    assert app.shortcut.running is True


def test_start_is_idempotent(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.start()

    assert window_backend.created == 1
    assert window_backend.started == 1


def test_shortcut_toggles_popup_visibility(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.toggle()

    assert app.visible is False
    assert window_backend.hidden == 1

    app.toggle()

    assert app.visible is True
    assert window_backend.shown == 1


def test_repeated_hide_does_not_repeat_backend_call(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.hide()
    app.hide()

    assert app.visible is False
    assert window_backend.hidden == 1


def test_repeated_show_does_not_repeat_backend_call(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.show()
    app.show()

    assert app.visible is True
    assert window_backend.shown == 0


def test_show_restores_hidden_popup(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.hide()
    app.show()

    assert app.visible is True
    assert window_backend.hidden == 1
    assert window_backend.shown == 1


def test_hide_does_not_stop_shortcut(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    window_backend.on_ready()

    app.hide()

    assert app.visible is False
    assert shortcut_backend.stopped == 0
    assert app.shortcut.running is True


def test_close_stops_shortcut_and_closes_popup(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    window_backend.on_ready()
    app.close()

    assert app.started is False
    assert app.visible is False
    assert app.closed is True
    assert shortcut_backend.stopped == 1
    assert window_backend.closed == 1


def test_close_is_idempotent(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.close()
    app.close()

    assert shortcut_backend.stopped == 0
    assert window_backend.closed == 1


def test_closed_application_cannot_restart(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.close()

    with pytest.raises(RuntimeError):
        app.start()


def test_closed_application_cannot_show(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    app.close()

    with pytest.raises(RuntimeError):
        app.show()


def test_toggle_before_start_does_nothing(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.toggle()

    assert app.visible is False
    assert window_backend.shown == 0
    assert window_backend.hidden == 0


def test_shortcut_callback_toggles_application(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.start()
    window_backend.on_ready()

    shortcut_backend.callback()

    assert app.visible is False
    assert window_backend.hidden == 1


def test_startup_failure_resets_application_state():
    class FailingPopup(PopupWindow):
        def open(self, on_ready=None):
            raise RuntimeError("Popup startup failed.")

    shortcut_backend = FakeShortcutBackend()
    shortcut = PopupShortcutController(
        on_trigger=lambda: None,
        backend=shortcut_backend,
    )

    app = PopupApplication(
        popup=FailingPopup(backend=FakeWindowBackend()),
        shortcut=shortcut,
    )

    with pytest.raises(RuntimeError, match="Popup startup failed"):
        app.start()

    assert app.started is False
    assert app.visible is False


def test_close_before_start_is_safe(application_parts):
    app, window_backend, shortcut_backend = application_parts

    app.close()

    assert app.closed is True
    assert app.started is False
    assert app.visible is False
    assert window_backend.closed == 0
    assert shortcut_backend.stopped == 0


def test_failed_show_does_not_mark_application_visible():
    class FailingShowBackend(FakeWindowBackend):
        def show(self):
            raise RuntimeError("Show failed.")

    window_backend = FailingShowBackend()
    popup = PopupWindow(backend=window_backend)
    app = PopupApplication(popup=popup)

    app.start()
    app.hide()

    with pytest.raises(RuntimeError, match="Show failed"):
        app.show()

    assert app.visible is False


def test_failed_hide_does_not_mark_application_hidden():
    class FailingHideBackend(FakeWindowBackend):
        def hide(self):
            raise RuntimeError("Hide failed.")

    window_backend = FailingHideBackend()
    popup = PopupWindow(backend=window_backend)
    app = PopupApplication(popup=popup)

    app.start()

    with pytest.raises(RuntimeError, match="Hide failed"):
        app.hide()

    assert app.visible is True
