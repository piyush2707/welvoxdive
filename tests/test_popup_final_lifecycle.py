from welvoxdive.desktop_popup import DesktopPopup
from welvoxdive.desktop_runtime import DesktopRuntime


class FakePopup:
    def __init__(self):
        self.started = False
        self.visible = False
        self.closed = False
        self.calls = []

    def start(self):
        self.started = True
        self.visible = True
        self.calls.append("start")

    def show(self):
        self.visible = True
        self.calls.append("show")

    def hide(self):
        self.visible = False
        self.calls.append("hide")

    def close(self):
        self.closed = True
        self.started = False
        self.visible = False
        self.calls.append("close")


def make_desktop():
    runtime = DesktopRuntime()
    popup = FakePopup()

    desktop = DesktopPopup(
        runtime=runtime,
        popup=popup,
    )

    return desktop, runtime, popup


def test_desktop_popup_starts_runtime_and_popup():
    desktop, runtime, popup = make_desktop()

    desktop.start()

    assert desktop.started is True
    assert runtime.snapshot().state.value == "running"
    assert popup.started is True
    assert popup.visible is True


def test_desktop_popup_start_is_idempotent():
    desktop, _, popup = make_desktop()

    desktop.start()
    desktop.start()

    assert popup.calls.count("start") == 1


def test_desktop_popup_hide_preserves_runtime():
    desktop, runtime, popup = make_desktop()

    desktop.start()
    desktop.hide()

    assert desktop.started is True
    assert runtime.snapshot().state.value == "running"
    assert popup.visible is False


def test_desktop_popup_can_show_after_hide():
    desktop, _, popup = make_desktop()

    desktop.start()
    desktop.hide()
    desktop.show()

    assert popup.visible is True
    assert popup.calls == ["start", "hide", "show"]


def test_desktop_popup_close_stops_everything():
    desktop, runtime, popup = make_desktop()

    desktop.start()
    desktop.close()

    assert desktop.started is False
    assert popup.closed is True
    assert runtime.snapshot().state.value == "closed"


def test_desktop_popup_close_is_idempotent():
    desktop, _, popup = make_desktop()

    desktop.start()
    desktop.close()
    desktop.close()

    assert popup.calls.count("close") == 1


def test_closed_desktop_popup_cannot_restart():
    desktop, _, _ = make_desktop()

    desktop.start()
    desktop.close()

    try:
        desktop.start()
    except RuntimeError:
        pass
    else:
        raise AssertionError("A closed desktop popup must not restart.")
