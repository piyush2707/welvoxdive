import pytest

from welvoxdive.desktop_platform import (
    DesktopPlatform,
    PlatformInfo,
)
from welvoxdive.desktop_runtime import DesktopRuntime
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)
from welvoxdive.screen_capture import (
    ScreenCaptureAdapter,
    ScreenFrame,
)


def make_runtime():
    platform = PlatformInfo(
        platform=DesktopPlatform.LINUX,
        system="Linux",
        release="test",
        version="test",
        machine="x86_64",
    )
    runtime = DesktopRuntime(platform)
    runtime.start()
    return runtime


class FakeScreenCapture(ScreenCaptureAdapter):
    def __init__(self, runtime, policy, frame=None):
        super().__init__(runtime, policy)
        self.frame = frame or ScreenFrame(
            data=b"fake-image-data",
            width=1920,
            height=1080,
        )
        self.capture_calls = 0

    def _capture_screen(self):
        self.capture_calls += 1
        return self.frame


def test_capture_succeeds_with_screen_permission():
    runtime = make_runtime()
    policy = PermissionPolicy(
        PermissionLevel.OBSERVE,
        screen_capture=True,
    )
    adapter = FakeScreenCapture(runtime, policy)

    result = adapter.capture()

    assert result.captured is True
    assert result.verdict.decision is Decision.ALLOW
    assert result.frame.width == 1920
    assert adapter.capture_calls == 1


def test_capture_is_denied_without_screen_permission():
    runtime = make_runtime()
    policy = PermissionPolicy(
        PermissionLevel.OBSERVE,
        screen_capture=False,
    )
    adapter = FakeScreenCapture(runtime, policy)

    result = adapter.capture()

    assert result.captured is False
    assert result.frame is None
    assert result.verdict.decision is Decision.DENY
    assert adapter.capture_calls == 0


def test_capture_is_denied_in_chat_only_mode():
    runtime = make_runtime()
    policy = PermissionPolicy(
        PermissionLevel.CHAT_ONLY,
        screen_capture=True,
    )
    adapter = FakeScreenCapture(runtime, policy)

    result = adapter.capture()

    assert result.captured is False
    assert result.verdict.decision is Decision.DENY
    assert adapter.capture_calls == 0


def test_capture_is_denied_during_emergency_stop():
    runtime = make_runtime()
    policy = PermissionPolicy(
        PermissionLevel.OBSERVE,
        screen_capture=True,
    )
    policy.emergency_stop()
    adapter = FakeScreenCapture(runtime, policy)

    result = adapter.capture()

    assert result.captured is False
    assert result.verdict.decision is Decision.DENY
    assert adapter.capture_calls == 0


def test_capture_requires_running_runtime():
    runtime = make_runtime()
    runtime.stop()

    policy = PermissionPolicy(
        PermissionLevel.OBSERVE,
        screen_capture=True,
    )
    adapter = FakeScreenCapture(runtime, policy)

    with pytest.raises(RuntimeError):
        adapter.capture()


def test_capture_rejects_invalid_adapter_result():
    runtime = make_runtime()
    policy = PermissionPolicy(
        PermissionLevel.OBSERVE,
        screen_capture=True,
    )

    class InvalidCapture(ScreenCaptureAdapter):
        def _capture_screen(self):
            return b"not-a-screen-frame"

    adapter = InvalidCapture(runtime, policy)

    with pytest.raises(TypeError):
        adapter.capture()


def test_screen_frame_rejects_empty_data():
    with pytest.raises(ValueError):
        ScreenFrame(
            data=b"",
            width=100,
            height=100,
        )


@pytest.mark.parametrize(
    "width,height",
    [
        (0, 100),
        (100, 0),
        (-1, 100),
        (100, -1),
        (True, 100),
    ],
)
def test_screen_frame_rejects_invalid_dimensions(width, height):
    with pytest.raises(ValueError):
        ScreenFrame(
            data=b"image",
            width=width,
            height=height,
        )


def test_screen_frame_rejects_unsupported_image_format():
    with pytest.raises(ValueError):
        ScreenFrame(
            data=b"image",
            width=100,
            height=100,
            mime_type="image/gif",
        )


def test_capture_is_not_called_when_permission_is_denied():
    runtime = make_runtime()
    policy = PermissionPolicy(
        PermissionLevel.OBSERVE,
        screen_capture=False,
    )
    adapter = FakeScreenCapture(runtime, policy)

    adapter.capture()

    assert adapter.capture_calls == 0
    assert len(policy.audit) == 1
