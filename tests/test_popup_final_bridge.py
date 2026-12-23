import json

from welvoxdive.desktop_platform import detect_platform
from welvoxdive.desktop_runtime import DesktopRuntime, RuntimeState
from welvoxdive.popup_bridge import PopupBridge


def make_runtime():
    platform_info = detect_platform(
        system="Windows",
        release="11",
        version="test",
        machine="AMD64",
    )

    return DesktopRuntime(platform_info=platform_info)


def test_popup_bridge_status_is_json_serializable():
    runtime = make_runtime()
    runtime.start()

    bridge = PopupBridge(runtime)
    status = bridge.get_status()

    serialized = json.dumps(status)

    assert isinstance(serialized, str)
    assert status["state"] == RuntimeState.RUNNING.value
    assert status["supported"] is True

    runtime.close()


def test_popup_bridge_reflects_runtime_shutdown():
    runtime = make_runtime()
    runtime.start()

    bridge = PopupBridge(runtime)
    runtime.close()

    status = bridge.get_status()

    assert status["state"] == RuntimeState.CLOSED.value


def test_popup_bridge_capabilities_are_a_list():
    runtime = make_runtime()
    runtime.start()
    runtime.register_capability("voice-assistant")

    bridge = PopupBridge(runtime)
    status = bridge.get_status()

    assert isinstance(status["capabilities"], list)
    assert "voice-assistant" in status["capabilities"]

    runtime.close()
