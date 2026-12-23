
from welvoxdive.desktop_popup import DesktopPopup
from welvoxdive.desktop_runtime import DesktopRuntime
from welvoxdive.popup_bridge import PopupBridge


def test_default_desktop_popup_creates_runtime_bridge(monkeypatch):
    captured = {}

    class FakeWindow:
        def __init__(self, js_api=None):
            captured["js_api"] = js_api

    class FakeApplication:
        def __init__(self, popup=None):
            captured["popup"] = popup

    monkeypatch.setattr(
        "welvoxdive.desktop_popup.PopupWindow",
        FakeWindow,
    )
    monkeypatch.setattr(
        "welvoxdive.desktop_popup.PopupApplication",
        FakeApplication,
    )

    runtime = DesktopRuntime()
    desktop = DesktopPopup(runtime=runtime)

    assert isinstance(desktop.bridge, PopupBridge)
    assert captured["js_api"] is desktop.bridge
    assert isinstance(captured["popup"], FakeWindow)


def test_custom_popup_does_not_create_default_bridge():
    runtime = DesktopRuntime()
    custom_popup = object()

    desktop = DesktopPopup(
        runtime=runtime,
        popup=custom_popup,
    )

    assert desktop.popup is custom_popup
    assert desktop.bridge is None
