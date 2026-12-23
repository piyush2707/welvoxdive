
import pytest

from welvoxdive.desktop_platform import detect_platform
from welvoxdive.desktop_runtime import DesktopRuntime, RuntimeState
from welvoxdive.popup_bridge import PopupBridge


@pytest.fixture
def running_runtime():
    platform_info = detect_platform(
        system="Windows",
        release="11",
        version="test",
        machine="AMD64",
    )

    runtime = DesktopRuntime(platform_info=platform_info)
    runtime.start()

    return runtime


def test_bridge_returns_runtime_status(running_runtime):
    bridge = PopupBridge(running_runtime)

    status = bridge.get_status()

    assert status["state"] == RuntimeState.RUNNING.value
    assert status["supported"] is True
    assert status["capabilities"] == []


def test_bridge_returns_registered_capabilities(running_runtime):
    running_runtime.register_capability("file-intelligence")
    running_runtime.register_capability("browser-automation")

    bridge = PopupBridge(running_runtime)

    status = bridge.get_status()

    assert status["capabilities"] == [
        "browser-automation",
        "file-intelligence",
    ]


def test_bridge_reflects_runtime_state_changes(running_runtime):
    bridge = PopupBridge(running_runtime)

    running_runtime.stop()

    status = bridge.get_status()

    assert status["state"] == RuntimeState.STOPPED.value


def test_bridge_rejects_invalid_runtime():
    with pytest.raises(TypeError):
        PopupBridge(object())
