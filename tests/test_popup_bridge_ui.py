
from welvoxdive.popup_ui import get_popup_ui_file


def test_popup_javascript_connects_to_python_bridge():
    script = get_popup_ui_file("app.js").read_text(encoding="utf-8")

    assert "function connectRuntimeBridge()" in script
    assert "window.pywebview.api.get_status()" in script
    assert '"pywebviewready"' in script


def test_popup_javascript_validates_runtime_status():
    script = get_popup_ui_file("app.js").read_text(encoding="utf-8")

    assert 'typeof status.state !== "string"' in script
    assert 'typeof status.supported !== "boolean"' in script
    assert "Array.isArray(status.capabilities)" in script


def test_popup_javascript_handles_bridge_errors():
    script = get_popup_ui_file("app.js").read_text(encoding="utf-8")

    assert "catch (error)" in script
    assert 'recordActivity("Desktop runtime connection unavailable")' in script


def test_popup_javascript_displays_runtime_status():
    script = get_popup_ui_file("app.js").read_text(encoding="utf-8")

    assert "Runtime connected" in script
    assert "runtimeStatus.state" in script
    assert "runtimeStatus.supported" in script


def test_popup_javascript_preserves_existing_interactions():
    script = get_popup_ui_file("app.js").read_text(encoding="utf-8")

    assert "function openSearch()" in script
    assert "function openHistory()" in script
    assert "function openMenu()" in script
    assert "function setAnimationPaused(" in script
    assert 'getElementById("get-started")' in script
    assert 'getElementById("stop-button")' in script
