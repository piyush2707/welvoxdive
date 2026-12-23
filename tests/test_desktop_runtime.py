
import pytest

from welvoxdive.desktop_platform import (
    DesktopPlatform,
    PlatformInfo,
)
from welvoxdive.desktop_runtime import (
    DesktopRuntime,
    RuntimeState,
)


def make_platform(family=DesktopPlatform.WINDOWS):
    return PlatformInfo(
        platform=family,
        system=family.value,
        release="test-release",
        version="test-version",
        machine="test-machine",
    )


def test_runtime_starts_on_supported_platform():
    runtime = DesktopRuntime(make_platform())

    snapshot = runtime.start()

    assert snapshot.state is RuntimeState.RUNNING
    assert snapshot.platform.platform is DesktopPlatform.WINDOWS


def test_runtime_stops_and_can_restart():
    runtime = DesktopRuntime(make_platform())

    runtime.start()
    stopped = runtime.stop()

    assert stopped.state is RuntimeState.STOPPED
    assert runtime.start().state is RuntimeState.RUNNING


def test_runtime_closes_permanently():
    runtime = DesktopRuntime(make_platform())

    runtime.start()
    snapshot = runtime.close()

    assert snapshot.state is RuntimeState.CLOSED

    with pytest.raises(RuntimeError):
        runtime.start()


def test_unsupported_platform_cannot_start():
    runtime = DesktopRuntime(make_platform(DesktopPlatform.UNKNOWN))

    with pytest.raises(RuntimeError):
        runtime.start()

    assert runtime.state is RuntimeState.STOPPED


def test_capability_requires_running_runtime():
    runtime = DesktopRuntime(make_platform())

    with pytest.raises(RuntimeError):
        runtime.register_capability("screen_capture")


def test_register_capability():
    runtime = DesktopRuntime(make_platform())
    runtime.start()

    snapshot = runtime.register_capability("screen_capture")

    assert snapshot.capabilities == ("screen_capture",)


def test_capabilities_are_sorted_and_unique():
    runtime = DesktopRuntime(make_platform())
    runtime.start()

    runtime.register_capability("window_control")
    runtime.register_capability("screen_capture")
    snapshot = runtime.register_capability("screen_capture")

    assert snapshot.capabilities == (
        "screen_capture",
        "window_control",
    )


@pytest.mark.parametrize("name", ["", "   ", None, 123])
def test_invalid_capability_name_is_rejected(name):
    runtime = DesktopRuntime(make_platform())
    runtime.start()

    with pytest.raises(ValueError):
        runtime.register_capability(name)


def test_close_clears_capabilities():
    runtime = DesktopRuntime(make_platform())
    runtime.start()
    runtime.register_capability("screen_capture")

    snapshot = runtime.close()

    assert snapshot.capabilities == ()


def test_stopping_closed_runtime_keeps_it_closed():
    runtime = DesktopRuntime(make_platform())
    runtime.close()

    snapshot = runtime.stop()

    assert snapshot.state is RuntimeState.CLOSED
