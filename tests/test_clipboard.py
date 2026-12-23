import pytest

from welvoxdive.clipboard import (
    ClipboardAdapter,
    ClipboardController,
    ClipboardOperation,
    ClipboardResult,
)
from welvoxdive.desktop_platform import DesktopPlatform, PlatformInfo
from welvoxdive.desktop_runtime import DesktopRuntime
from welvoxdive.permissions import Decision, PermissionLevel, PermissionPolicy


def make_runtime():
    platform = PlatformInfo(
        platform=DesktopPlatform.LINUX,
        system="Linux",
        release="test",
        version="test",
        machine="test",
    )
    runtime = DesktopRuntime(platform)
    runtime.start()
    return runtime


class FakeClipboardAdapter(ClipboardAdapter):
    def __init__(self, runtime, controller):
        super().__init__(runtime, controller)
        self.value = "initial clipboard"
        self.writes = []

    def _read_clipboard(self):
        return self.value

    def _write_clipboard(self, text):
        self.value = text
        self.writes.append(text)


def make_controller():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    return policy, ClipboardController(policy)


def test_clipboard_read_requires_explicit_approval():
    policy, controller = make_controller()
    result = controller.request_read()

    assert result.decision is Decision.ASK
    assert result.authorization_token is not None

    approved = controller.approve(result.authorization_token)

    assert approved.approved
    assert approved.operation is ClipboardOperation.READ


def test_clipboard_write_requires_explicit_approval():
    policy, controller = make_controller()
    result = controller.request_write("hello")

    assert result.decision is Decision.ASK

    approved = controller.approve(result.authorization_token)

    assert approved.approved
    assert approved.request.text == "hello"


def test_adapter_reads_only_after_approval():
    runtime = make_runtime()
    policy, controller = make_controller()
    adapter = FakeClipboardAdapter(runtime, controller)

    pending = controller.request_read()

    with pytest.raises(PermissionError):
        adapter.read(pending)

    approved = controller.approve(pending.authorization_token)

    assert adapter.read(approved) == "initial clipboard"


def test_adapter_writes_only_after_approval():
    runtime = make_runtime()
    policy, controller = make_controller()
    adapter = FakeClipboardAdapter(runtime, controller)

    pending = controller.request_write("new clipboard text")

    with pytest.raises(PermissionError):
        adapter.write(pending)

    approved = controller.approve(pending.authorization_token)
    adapter.write(approved)

    assert adapter.value == "new clipboard text"
    assert adapter.writes == ["new clipboard text"]


def test_rejected_request_cannot_be_approved():
    policy, controller = make_controller()
    pending = controller.request_read()

    rejected = controller.reject(pending.authorization_token)

    assert rejected.decision is Decision.DENY

    with pytest.raises(KeyError):
        controller.approve(pending.authorization_token)


def test_authorization_is_single_use():
    runtime = make_runtime()
    policy, controller = make_controller()
    adapter = FakeClipboardAdapter(runtime, controller)

    pending = controller.request_read()
    approved = controller.approve(pending.authorization_token)

    assert adapter.read(approved) == "initial clipboard"

    with pytest.raises(PermissionError):
        adapter.read(approved)


def test_wrong_operation_does_not_consume_authorization():
    policy, controller = make_controller()
    pending = controller.request_read()
    approved = controller.approve(pending.authorization_token)

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            approved.authorization_token,
            ClipboardOperation.WRITE,
        )

    request = controller.consume_authorization(
        approved.authorization_token,
        ClipboardOperation.READ,
    )

    assert request.operation is ClipboardOperation.READ


def test_chat_only_policy_denies_clipboard_access():
    policy = PermissionPolicy(PermissionLevel.CHAT_ONLY)
    controller = ClipboardController(policy)

    result = controller.request_read()

    assert result.decision is Decision.DENY
    assert result.authorization_token is None


def test_ask_first_policy_still_requires_explicit_approval():
    policy = PermissionPolicy(PermissionLevel.ASK_FIRST)
    controller = ClipboardController(policy)

    result = controller.request_write("safe text")

    assert result.decision is Decision.ASK
    assert controller.approve(result.authorization_token).approved


def test_emergency_stop_blocks_approval():
    policy, controller = make_controller()
    pending = controller.request_read()

    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.approve(pending.authorization_token)


def test_emergency_stop_blocks_token_consumption():
    policy, controller = make_controller()
    pending = controller.request_read()
    approved = controller.approve(pending.authorization_token)

    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            approved.authorization_token,
            ClipboardOperation.READ,
        )


@pytest.mark.parametrize("text", [None, 123, [], {}])
def test_non_string_clipboard_text_is_rejected(text):
    _, controller = make_controller()

    with pytest.raises(TypeError):
        controller.request_write(text)


@pytest.mark.parametrize(
    "text",
    ["bad\x00text", "x" * (ClipboardController.MAX_TEXT_LENGTH + 1)],
)
def test_invalid_or_oversized_clipboard_text_is_rejected(text):
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_write(text)


def test_empty_clipboard_text_can_be_written():
    _, controller = make_controller()

    pending = controller.request_write("")
    approved = controller.approve(pending.authorization_token)

    assert approved.request.text == ""


def test_fabricated_approval_is_rejected():
    runtime = make_runtime()
    _, controller = make_controller()
    adapter = FakeClipboardAdapter(runtime, controller)

    fabricated = ClipboardResult(
        decision=Decision.ALLOW,
        operation=ClipboardOperation.READ,
        reason="fake approval",
        authorization_token="fabricated-token",
        request=None,
    )

    with pytest.raises(PermissionError):
        adapter.read(fabricated)


def test_adapter_requires_running_runtime():
    runtime = make_runtime()
    _, controller = make_controller()
    adapter = FakeClipboardAdapter(runtime, controller)

    pending = controller.request_read()
    approved = controller.approve(pending.authorization_token)
    runtime.stop()

    with pytest.raises(RuntimeError):
        adapter.read(approved)


def test_adapter_rejects_wrong_dependencies():
    _, controller = make_controller()

    with pytest.raises(TypeError):
        FakeClipboardAdapter(object(), controller)

    with pytest.raises(TypeError):
        FakeClipboardAdapter(make_runtime(), object())


def test_adapter_is_abstract():
    runtime = make_runtime()
    _, controller = make_controller()

    with pytest.raises(TypeError):
        ClipboardAdapter(runtime, controller)


def test_invalid_operation_type_is_rejected():
    _, controller = make_controller()

    with pytest.raises(TypeError):
        controller.consume_authorization(
            "some-token",
            "read",
        )
