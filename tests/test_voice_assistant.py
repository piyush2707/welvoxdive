import pytest

from welvoxdive.actions import ActionKind
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)
from welvoxdive.voice_assistant import (
    VoiceAssistantController,
    VoiceOperation,
    VoiceRequest,
    VoiceState,
    VoiceResult,
)
from welvoxdive.voice_adapter import VoiceAdapter


def make_controller(level=PermissionLevel.TRUSTED):
    policy = PermissionPolicy(level)
    controller = VoiceAssistantController(policy)
    return controller, policy


class FakeVoiceAdapter(VoiceAdapter):
    def __init__(self, controller):
        super().__init__(controller)
        self.started = []
        self.stop_calls = 0

    def _start_listening(self, request):
        self.started.append(request)

    def _stop_listening(self):
        self.stop_calls += 1


def approve_listening(controller, wake_phrase=None):
    pending = controller.request_start_listening(wake_phrase)
    assert pending.decision is Decision.ASK
    return controller.approve(pending.authorization_token)


def test_controller_requires_permission_policy():
    with pytest.raises(TypeError):
        VoiceAssistantController("invalid")


def test_initial_state_is_idle():
    controller, _ = make_controller()

    assert controller.state is VoiceState.IDLE
    assert controller.listening is False


def test_microphone_request_requires_explicit_approval():
    controller, policy = make_controller()

    result = controller.request_start_listening()

    assert result.decision is Decision.ASK
    assert result.approved is False
    assert result.authorization_token is not None
    assert result.operation is VoiceOperation.START_LISTENING
    assert controller.state is VoiceState.IDLE
    assert policy.audit[-1].kind is ActionKind.VOICE_LISTEN


def test_wake_phrase_request_requires_explicit_approval():
    controller, policy = make_controller()

    result = controller.request_start_listening("Hello Welvox")

    assert result.decision is Decision.ASK
    assert result.approved is False
    assert result.request.wake_phrase == "Hello Welvox"
    assert policy.audit[-1].kind is ActionKind.VOICE_WAKE_PHRASE


def test_trusted_permission_does_not_bypass_microphone_approval():
    controller, _ = make_controller(PermissionLevel.TRUSTED)

    result = controller.request_start_listening()

    assert result.decision is Decision.ASK
    assert controller.state is VoiceState.IDLE


def test_ask_first_requires_explicit_microphone_approval():
    controller, _ = make_controller(PermissionLevel.ASK_FIRST)

    result = controller.request_start_listening()

    assert result.decision is Decision.ASK
    assert result.authorization_token is not None


def test_chat_only_denies_microphone_access():
    controller, _ = make_controller(PermissionLevel.CHAT_ONLY)

    result = controller.request_start_listening()

    assert result.decision is Decision.DENY
    assert result.authorization_token is None
    assert controller.state is VoiceState.IDLE


def test_observe_level_denies_microphone_access():
    controller, _ = make_controller(PermissionLevel.OBSERVE)

    result = controller.request_start_listening()

    assert result.decision is Decision.DENY
    assert controller.state is VoiceState.IDLE


def test_approval_starts_authorized_session():
    controller, _ = make_controller()

    pending = controller.request_start_listening()
    approved = controller.approve(pending.authorization_token)

    assert approved.decision is Decision.ALLOW
    assert approved.approved
    assert controller.state is VoiceState.LISTENING
    assert controller.listening is True


def test_approved_wake_phrase_is_preserved():
    controller, _ = make_controller()

    approved = approve_listening(controller, "Hello Welvox")

    assert approved.request.wake_phrase == "Hello Welvox"
    assert controller.wake_phrase == "Hello Welvox"


def test_rejected_request_does_not_start_listening():
    controller, _ = make_controller()

    pending = controller.request_start_listening()
    rejected = controller.reject(pending.authorization_token)

    assert rejected.decision is Decision.DENY
    assert rejected.approved is False
    assert controller.state is VoiceState.IDLE


def test_rejected_request_cannot_be_approved_later():
    controller, _ = make_controller()

    pending = controller.request_start_listening()
    controller.reject(pending.authorization_token)

    with pytest.raises(KeyError):
        controller.approve(pending.authorization_token)


def test_unknown_approval_token_is_rejected():
    controller, _ = make_controller()

    with pytest.raises(KeyError):
        controller.approve("unknown-token")


def test_unknown_rejection_token_is_rejected():
    controller, _ = make_controller()

    with pytest.raises(KeyError):
        controller.reject("unknown-token")


def test_approval_token_can_only_be_used_once():
    controller, _ = make_controller()

    pending = controller.request_start_listening()
    approved = controller.approve(pending.authorization_token)

    controller.consume_authorization(
        approved.authorization_token,
        VoiceOperation.START_LISTENING,
    )

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            approved.authorization_token,
            VoiceOperation.START_LISTENING,
        )


def test_wrong_operation_does_not_consume_authorization():
    controller, _ = make_controller()

    approved = approve_listening(controller)

    with pytest.raises(TypeError):
        controller.consume_authorization(
            approved.authorization_token,
            "invalid",
        )

    request = controller.consume_authorization(
        approved.authorization_token,
        VoiceOperation.START_LISTENING,
    )

    assert request.operation is VoiceOperation.START_LISTENING


def test_emergency_stop_denies_new_voice_requests():
    controller, policy = make_controller()
    policy.emergency_stop()

    result = controller.request_start_listening()

    assert result.decision is Decision.DENY
    assert result.authorization_token is None


def test_emergency_stop_invalidates_existing_authorization():
    controller, policy = make_controller()

    approved = approve_listening(controller)
    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            approved.authorization_token,
            VoiceOperation.START_LISTENING,
        )


def test_emergency_stop_blocks_approval_of_pending_request():
    controller, policy = make_controller()

    pending = controller.request_start_listening()
    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.approve(pending.authorization_token)


def test_local_stop_invalidates_pending_requests():
    controller, _ = make_controller()

    pending = controller.request_start_listening()
    controller.stop()

    assert controller.state is VoiceState.STOPPED

    with pytest.raises(KeyError):
        controller.approve(pending.authorization_token)


def test_local_stop_invalidates_authorized_requests():
    controller, _ = make_controller()

    approved = approve_listening(controller)
    controller.stop()

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            approved.authorization_token,
            VoiceOperation.START_LISTENING,
        )


def test_reset_returns_local_stop_to_idle():
    controller, _ = make_controller()

    controller.stop()
    controller.reset()

    assert controller.state is VoiceState.IDLE


def test_reset_is_denied_during_global_emergency_stop():
    controller, policy = make_controller()

    controller.stop()
    policy.emergency_stop()

    with pytest.raises(PermissionError):
        controller.reset()


def test_reset_is_only_allowed_from_stopped_state():
    controller, _ = make_controller()

    with pytest.raises(RuntimeError):
        controller.reset()


def test_emergency_stop_stops_voice_and_global_policy():
    controller, policy = make_controller()

    controller.emergency_stop()

    assert controller.state is VoiceState.STOPPED
    assert policy.stopped


def test_processing_requires_listening_state():
    controller, _ = make_controller()

    with pytest.raises(RuntimeError):
        controller.begin_processing()


def test_listening_can_transition_to_processing():
    controller, _ = make_controller()

    approve_listening(controller)
    controller.begin_processing()

    assert controller.state is VoiceState.PROCESSING
    assert controller.listening is False


def test_transcript_finishes_processing_session():
    controller, _ = make_controller()

    approve_listening(controller)
    controller.begin_processing()

    transcript = controller.finish_processing("  Open my browser  ")

    assert transcript == "Open my browser"
    assert controller.state is VoiceState.IDLE


def test_processing_rejects_empty_transcript():
    controller, _ = make_controller()

    approve_listening(controller)
    controller.begin_processing()

    with pytest.raises(ValueError):
        controller.finish_processing("   ")


def test_processing_rejects_invalid_transcript():
    controller, _ = make_controller()

    approve_listening(controller)
    controller.begin_processing()

    with pytest.raises(ValueError):
        controller.finish_processing("hello\x00world")


def test_processing_rejects_non_string_transcript():
    controller, _ = make_controller()

    approve_listening(controller)
    controller.begin_processing()

    with pytest.raises(TypeError):
        controller.finish_processing(None)


def test_transcript_cannot_finish_before_processing():
    controller, _ = make_controller()

    approve_listening(controller)

    with pytest.raises(RuntimeError):
        controller.finish_processing("hello")


def test_wake_phrase_rejects_empty_value():
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_start_listening("   ")


def test_wake_phrase_rejects_null_byte():
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_start_listening("hello\x00world")


def test_wake_phrase_rejects_oversized_value():
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_start_listening("x" * 101)


def test_wake_phrase_rejects_non_string_value():
    controller, _ = make_controller()

    with pytest.raises(ValueError):
        controller.request_start_listening(123)


def test_second_request_is_denied_while_listening():
    controller, _ = make_controller()

    approve_listening(controller)

    result = controller.request_start_listening()

    assert result.decision is Decision.DENY


def test_adapter_requires_controller():
    with pytest.raises(TypeError):
        FakeVoiceAdapter("invalid")


def test_adapter_requires_approved_result():
    controller, _ = make_controller()
    adapter = FakeVoiceAdapter(controller)

    pending = controller.request_start_listening()

    with pytest.raises(PermissionError):
        adapter.start(pending)

    assert adapter.started == []


def test_adapter_starts_only_after_approval():
    controller, _ = make_controller()
    adapter = FakeVoiceAdapter(controller)

    approved = approve_listening(controller)
    request = adapter.start(approved)

    assert request.operation is VoiceOperation.START_LISTENING
    assert adapter.started == [request]


def test_adapter_preserves_wake_phrase():
    controller, _ = make_controller()
    adapter = FakeVoiceAdapter(controller)

    approved = approve_listening(controller, "Hello Welvox")
    request = adapter.start(approved)

    assert request.wake_phrase == "Hello Welvox"
    assert controller.wake_phrase == "Hello Welvox"


def test_adapter_start_consumes_authorization_once():
    controller, _ = make_controller()
    adapter = FakeVoiceAdapter(controller)

    approved = approve_listening(controller)
    adapter.start(approved)

    with pytest.raises(PermissionError):
        adapter.start(approved)

    assert len(adapter.started) == 1


def test_adapter_start_rejects_fabricated_result():
    controller, _ = make_controller()
    adapter = FakeVoiceAdapter(controller)

    fabricated = VoiceResult(
        decision=Decision.ALLOW,
        operation=VoiceOperation.START_LISTENING,
        state=VoiceState.LISTENING,
        reason="fake approval",
        authorization_token="fake-token",
        request=VoiceRequest(VoiceOperation.START_LISTENING),
    )

    with pytest.raises(PermissionError):
        adapter.start(fabricated)

    assert adapter.started == []


def test_adapter_stop_stops_controller():
    controller, _ = make_controller()
    adapter = FakeVoiceAdapter(controller)

    approve_listening(controller)
    adapter.stop()

    assert adapter.stop_calls == 1
    assert controller.state is VoiceState.STOPPED


def test_adapter_start_failure_stops_controller():
    controller, _ = make_controller()

    class BrokenAdapter(VoiceAdapter):
        def _start_listening(self, request):
            raise RuntimeError("microphone unavailable")

        def _stop_listening(self):
            pass

    adapter = BrokenAdapter(controller)
    approved = approve_listening(controller)

    with pytest.raises(RuntimeError):
        adapter.start(approved)

    assert controller.state is VoiceState.STOPPED


def test_adapter_is_abstract():
    controller, _ = make_controller()

    with pytest.raises(TypeError):
        VoiceAdapter(controller)
