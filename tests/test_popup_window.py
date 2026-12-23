
from pathlib import Path

import pytest

from welvoxdive.popup_window import PopupWindow


class FakeBackend:
    def __init__(self, screen_bounds=(0, 0, 1920, 1080)):
        self.created = []
        self.started = 0
        self.shown = 0
        self.hidden = 0
        self.closed = 0
        self.on_ready = None
        self.popup = None
        self.open_state_during_start = None
        self.screen_bounds = screen_bounds
        self.fail_start = False
        self.fail_show = False
        self.fail_hide = False
        self.fail_close = False

    def get_screen_bounds(self):
        return self.screen_bounds

    def create_window(
        self,
        title,
        url,
        width,
        height,
        resizable,
        on_top,
        x=None,
        y=None,
    ):
        window = {
            "title": title,
            "url": url,
            "width": width,
            "height": height,
            "resizable": resizable,
            "on_top": on_top,
            "x": x,
            "y": y,
        }
        self.created.append(window)
        return window

    def start(self, on_ready=None):
        self.started += 1
        self.on_ready = on_ready

        if self.popup is not None:
            self.open_state_during_start = self.popup.is_open

        if self.fail_start:
            raise RuntimeError("Window startup failed.")

    def show(self):
        self.shown += 1
        if self.fail_show:
            raise RuntimeError("Window show failed.")

    def hide(self):
        self.hidden += 1
        if self.fail_hide:
            raise RuntimeError("Window hide failed.")

    def close(self):
        self.closed += 1
        if self.fail_close:
            raise RuntimeError("Window close failed.")


def make_popup(backend):
    popup = PopupWindow(backend=backend)
    backend.popup = popup
    return popup


def test_default_window_configuration():
    backend = FakeBackend()
    popup = make_popup(backend)

    assert popup.title == "WelvoxDive"
    assert popup.width == 654
    assert popup.height == 844
    assert popup.resizable is False
    assert popup.on_top is True
    assert popup.is_open is False
    assert popup.is_visible is False
    assert popup.is_closed is False


@pytest.mark.parametrize("width", [True, False, 319, 0, -1, 320.5])
def test_invalid_width_is_rejected(width):
    with pytest.raises(ValueError):
        PopupWindow(width=width, backend=FakeBackend())


@pytest.mark.parametrize("height", [True, False, 479, 0, -1, 480.5])
def test_invalid_height_is_rejected(height):
    with pytest.raises(ValueError):
        PopupWindow(height=height, backend=FakeBackend())


@pytest.mark.parametrize("title", ["", "   ", None, 123])
def test_invalid_title_is_rejected(title):
    with pytest.raises(ValueError):
        PopupWindow(title=title, backend=FakeBackend())


@pytest.mark.parametrize(
    "options",
    [
        {"resizable": 1},
        {"resizable": None},
        {"on_top": "yes"},
        {"on_top": None},
    ],
)
def test_invalid_window_options_are_rejected(options):
    with pytest.raises(TypeError):
        PopupWindow(backend=FakeBackend(), **options)


def test_open_creates_native_window_with_bundled_ui():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()

    assert popup.is_open is True
    assert popup.is_visible is True
    assert popup.is_closed is False
    assert backend.started == 1
    assert len(backend.created) == 1

    window = backend.created[0]
    assert window["title"] == "WelvoxDive"
    assert window["width"] == 654
    assert window["height"] == 844
    assert window["resizable"] is False
    assert window["on_top"] is True
    assert window["url"].startswith("file:")

    ui_path = Path(window["url"].removeprefix("file://"))
    assert ui_path.name == "index.html"


def test_popup_is_positioned_at_top_middle_of_screen():
    backend = FakeBackend((0, 0, 1920, 1080))
    popup = make_popup(backend)

    popup.open()

    window = backend.created[0]
    assert window["x"] == (1920 - 654) // 2
    assert window["y"] == 40


def test_popup_respects_screen_origin():
    backend = FakeBackend((100, 50, 1600, 900))
    popup = make_popup(backend)

    popup.open()

    window = backend.created[0]
    assert window["x"] == 100 + (1600 - 654) // 2
    assert window["y"] == 90


def test_popup_fits_smaller_screen():
    backend = FakeBackend((0, 0, 800, 600))
    popup = make_popup(backend)

    popup.open()

    window = backend.created[0]
    assert window["width"] == 654
    assert window["height"] == 600
    assert window["x"] == 73
    assert window["y"] == 0


def test_popup_fits_narrow_screen():
    backend = FakeBackend((0, 0, 500, 900))
    popup = make_popup(backend)

    popup.open()

    window = backend.created[0]
    assert window["width"] == 500
    assert window["height"] == 844
    assert window["x"] == 0
    assert window["y"] == 40


def test_popup_handles_screen_smaller_than_minimum_window_size():
    backend = FakeBackend((0, 0, 180, 400))
    popup = make_popup(backend)

    popup.open()

    window = backend.created[0]
    assert window["width"] == 180
    assert window["height"] == 400
    assert window["x"] == 0
    assert window["y"] == 0


@pytest.mark.parametrize(
    "screen_bounds",
    [
        None,
        (0, 0, 0, 1080),
        (0, 0, 1920, 0),
    ],
)
def test_popup_uses_default_size_when_screen_bounds_are_unavailable(
    screen_bounds,
):
    backend = FakeBackend(screen_bounds)
    popup = make_popup(backend)

    popup.open()

    window = backend.created[0]
    assert window["width"] == 654
    assert window["height"] == 844
    assert window["x"] is None
    assert window["y"] is None


def test_window_is_marked_open_before_backend_starts():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()

    assert backend.open_state_during_start is True


def test_open_passes_startup_callback_to_backend():
    backend = FakeBackend()
    popup = make_popup(backend)

    def on_ready():
        pass

    popup.open(on_ready=on_ready)

    assert backend.on_ready is on_ready
    assert popup.is_open is True


def test_open_without_callback_passes_none():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()

    assert backend.on_ready is None


def test_non_callable_startup_callback_is_rejected():
    backend = FakeBackend()
    popup = make_popup(backend)

    with pytest.raises(TypeError, match="on_ready must be callable"):
        popup.open(on_ready="invalid")


def test_open_only_starts_once():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.open()

    assert backend.started == 1
    assert len(backend.created) == 1


def test_show_opens_window_when_not_open():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.show()

    assert popup.is_open is True
    assert popup.is_visible is True
    assert backend.started == 1
    assert backend.shown == 0


def test_show_existing_hidden_window():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.hide()
    popup.show()

    assert popup.is_visible is True
    assert backend.shown == 1


def test_show_visible_window_does_not_repeat_backend_call():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.show()
    popup.show()

    assert backend.shown == 0
    assert popup.is_visible is True


def test_hide_existing_window():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.hide()

    assert popup.is_visible is False
    assert backend.hidden == 1


def test_hide_hidden_window_does_not_repeat_backend_call():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.hide()
    popup.hide()

    assert backend.hidden == 1
    assert popup.is_visible is False


def test_hide_before_open_is_safe():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.hide()

    assert backend.hidden == 0
    assert popup.is_open is False
    assert popup.is_visible is False


def test_failed_show_keeps_popup_hidden():
    backend = FakeBackend()
    popup = make_popup(backend)
    popup.open()
    popup.hide()
    backend.fail_show = True

    with pytest.raises(RuntimeError, match="Window show failed"):
        popup.show()

    assert popup.is_visible is False


def test_failed_hide_keeps_popup_visible():
    backend = FakeBackend()
    popup = make_popup(backend)
    popup.open()
    backend.fail_hide = True

    with pytest.raises(RuntimeError, match="Window hide failed"):
        popup.hide()

    assert popup.is_visible is True


def test_close_existing_window():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.close()

    assert popup.is_open is False
    assert popup.is_visible is False
    assert popup.is_closed is True
    assert backend.closed == 1


def test_close_is_idempotent():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.close()
    popup.close()

    assert backend.closed == 1


def test_close_before_open_is_safe():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.close()

    assert popup.is_open is False
    assert popup.is_visible is False
    assert popup.is_closed is True
    assert backend.closed == 0


def test_closed_window_cannot_be_reopened():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.close()

    with pytest.raises(RuntimeError):
        popup.open()


def test_closed_window_cannot_be_shown():
    backend = FakeBackend()
    popup = make_popup(backend)

    popup.open()
    popup.close()

    with pytest.raises(RuntimeError):
        popup.show()


def test_failed_startup_resets_window_state():
    backend = FakeBackend()
    backend.fail_start = True
    popup = make_popup(backend)

    with pytest.raises(RuntimeError, match="Window startup failed"):
        popup.open()

    assert popup.is_open is False
    assert popup.is_visible is False
    assert backend.closed == 1


def test_failed_close_still_marks_window_closed():
    backend = FakeBackend()
    popup = make_popup(backend)
    popup.open()
    backend.fail_close = True

    with pytest.raises(RuntimeError, match="Window close failed"):
        popup.close()

    assert popup.is_open is False
    assert popup.is_visible is False
    assert popup.is_closed is True
