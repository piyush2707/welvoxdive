
from types import SimpleNamespace

from welvoxdive.popup_window import PopupWindow, PyWebViewBackend


class FakeBridgeBackend:
    def __init__(self):
        self.options = None
        self.started = False

    def get_screen_bounds(self):
        return (0, 0, 1920, 1080)

    def create_window(self, **kwargs):
        self.options = kwargs
        return object()

    def start(self, on_ready=None):
        self.started = True

    def show(self):
        pass

    def hide(self):
        pass

    def close(self):
        pass


def test_popup_window_passes_bridge_to_backend():
    bridge = object()
    backend = FakeBridgeBackend()
    popup = PopupWindow(backend=backend, js_api=bridge)

    popup.open()

    assert backend.options["js_api"] is bridge
    assert backend.started is True


def test_popup_window_omits_bridge_when_not_configured():
    backend = FakeBridgeBackend()
    popup = PopupWindow(backend=backend)

    popup.open()

    assert "js_api" not in backend.options


def test_pywebview_backend_forwards_bridge_to_create_window():
    bridge = object()
    captured = {}

    def create_window(**kwargs):
        captured.update(kwargs)
        return object()

    backend = object.__new__(PyWebViewBackend)
    backend._webview = SimpleNamespace(
        create_window=create_window,
    )
    backend._window = None

    backend.create_window(
        title="WelvoxDive",
        url="file:///popup/index.html",
        width=654,
        height=844,
        resizable=False,
        on_top=True,
        js_api=bridge,
    )

    assert captured["js_api"] is bridge
    assert captured["title"] == "WelvoxDive"


def test_pywebview_backend_omits_missing_bridge():
    captured = {}

    def create_window(**kwargs):
        captured.update(kwargs)
        return object()

    backend = object.__new__(PyWebViewBackend)
    backend._webview = SimpleNamespace(
        create_window=create_window,
    )
    backend._window = None

    backend.create_window(
        title="WelvoxDive",
        url="file:///popup/index.html",
        width=654,
        height=844,
        resizable=False,
        on_top=True,
    )

    assert "js_api" not in captured
