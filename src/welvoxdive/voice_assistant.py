"""Permission-controlled voice session management.

This module provides the secure lifecycle foundation for voice input.
It does not implement microphone access or speech recognition.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .actions import Action, ActionKind
from .permissions import Decision, PermissionPolicy


class VoiceState(str, Enum):
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    STOPPED = "stopped"


class VoiceOperation(str, Enum):
    START_LISTENING = "start_listening"


@dataclass(frozen=True)
class VoiceRequest:
    """A request to start a voice session."""

    operation: VoiceOperation
    wake_phrase: Optional[str] = None


@dataclass(frozen=True)
class VoiceResult:
    """The result of a voice-session permission decision."""

    decision: Decision
    operation: VoiceOperation
    state: VoiceState
    reason: str
    authorization_token: Optional[str] = None
    request: Optional[VoiceRequest] = None

    @property
    def approved(self) -> bool:
        return (
            self.decision is Decision.ALLOW
            and self.authorization_token is not None
        )


class VoiceAssistantController:
    """Controls voice-session permissions and lifecycle."""

    def __init__(self, policy: PermissionPolicy) -> None:
        if not isinstance(policy, PermissionPolicy):
            raise TypeError("policy must be a PermissionPolicy.")

        self._policy = policy
        self._state = VoiceState.IDLE
        self._pending: dict[str, VoiceRequest] = {}
        self._authorized: dict[str, VoiceRequest] = {}

    @property
    def state(self) -> VoiceState:
        return self._state

    @property
    def listening(self) -> bool:
        return self._state is VoiceState.LISTENING

    @property
    def wake_phrase(self) -> Optional[str]:
        """Return the configured phrase for the current session."""
        if self._active_request is None:
            return None
        return self._active_request.wake_phrase

    @property
    def _active_request(self) -> Optional[VoiceRequest]:
        for request in self._authorized.values():
            return request
        return None

    def request_start_listening(
        self,
        wake_phrase: Optional[str] = None,
    ) -> VoiceResult:
        """Request permission before microphone listening can begin."""

        if self._policy.stopped:
            return self._result(
                Decision.DENY,
                "The system is emergency-stopped.",
            )

        if self._state is not VoiceState.IDLE:
            return self._result(
                Decision.DENY,
                "A voice session is not available in the current state.",
            )

        if wake_phrase is not None:
            if not isinstance(wake_phrase, str):
                raise ValueError("wake_phrase must be a string or None.")

            wake_phrase = wake_phrase.strip()

            if (
                not wake_phrase
                or "\x00" in wake_phrase
                or len(wake_phrase) > 100
            ):
                raise ValueError("The wake phrase is invalid.")

        operation = VoiceOperation.START_LISTENING

        if wake_phrase is None:
            kind = ActionKind.VOICE_LISTEN
            description = "Start microphone listening."
        else:
            kind = ActionKind.VOICE_WAKE_PHRASE
            description = "Enable listening with a wake phrase."

        action = Action(
            kind=kind,
            description=description,
            params={"wake_phrase": wake_phrase},
        )

        verdict = self._policy.check(action)

        if verdict.decision is Decision.DENY:
            return self._result(
                Decision.DENY,
                verdict.reason,
            )

        if verdict.decision is Decision.ALLOW:
            return self._result(
                Decision.DENY,
                "Microphone access must receive explicit approval.",
            )

        token = secrets.token_urlsafe(32)
        request = VoiceRequest(operation, wake_phrase)
        self._pending[token] = request

        return VoiceResult(
            decision=Decision.ASK,
            operation=operation,
            state=self._state,
            reason=verdict.reason,
            authorization_token=token,
            request=request,
        )

    def approve(self, token: str) -> VoiceResult:
        """Approve one pending microphone request."""

        if not isinstance(token, str) or not token:
            raise ValueError("An approval token is required.")

        if self._policy.stopped:
            raise PermissionError("The system is emergency-stopped.")

        request = self._pending.get(token)

        if request is None:
            raise KeyError("Unknown or expired voice approval token.")

        if self._state is not VoiceState.IDLE:
            raise PermissionError("The voice session is not idle.")

        kind = (
            ActionKind.VOICE_LISTEN
            if request.wake_phrase is None
            else ActionKind.VOICE_WAKE_PHRASE
        )

        verdict = self._policy.check(
            Action(
                kind=kind,
                description="Confirm microphone access.",
                params={"wake_phrase": request.wake_phrase},
            )
        )

        if verdict.decision is not Decision.ASK:
            raise PermissionError(verdict.reason)

        del self._pending[token]

        authorization = secrets.token_urlsafe(32)
        self._authorized[authorization] = request
        self._state = VoiceState.LISTENING

        return VoiceResult(
            decision=Decision.ALLOW,
            operation=request.operation,
            state=self._state,
            reason="Microphone access was approved.",
            authorization_token=authorization,
            request=request,
        )

    def reject(self, token: str) -> VoiceResult:
        """Reject a pending microphone request."""

        if not isinstance(token, str) or not token:
            raise ValueError("A rejection token is required.")

        request = self._pending.pop(token, None)

        if request is None:
            raise KeyError("Unknown or expired voice approval token.")

        return VoiceResult(
            decision=Decision.DENY,
            operation=request.operation,
            state=self._state,
            reason="The user rejected microphone access.",
            request=request,
        )

    def consume_authorization(
        self,
        token: str,
        operation: VoiceOperation,
    ) -> VoiceRequest:
        """Consume a valid microphone authorization exactly once."""

        if not isinstance(token, str) or not token:
            raise PermissionError("A valid authorization token is required.")

        if not isinstance(operation, VoiceOperation):
            raise TypeError("operation must be a VoiceOperation.")

        if self._policy.stopped:
            raise PermissionError("The system is emergency-stopped.")

        if self._state is not VoiceState.LISTENING:
            raise PermissionError("The voice session is not listening.")

        request = self._authorized.get(token)

        if request is None:
            raise PermissionError("Invalid or already used authorization.")

        if request.operation is not operation:
            raise PermissionError("Authorization operation mismatch.")

        del self._authorized[token]
        return request

    def begin_processing(self) -> None:
        """Move an active voice session into processing state."""

        if self._policy.stopped:
            raise PermissionError("The system is emergency-stopped.")

        if self._state is not VoiceState.LISTENING:
            raise RuntimeError("Voice input is not currently listening.")

        self._state = VoiceState.PROCESSING

    def finish_processing(self, transcript: str) -> str:
        """Validate a transcript and finish the current voice session."""

        if self._policy.stopped:
            raise PermissionError("The system is emergency-stopped.")

        if self._state is not VoiceState.PROCESSING:
            raise RuntimeError("Voice input is not being processed.")

        if not isinstance(transcript, str):
            raise TypeError("transcript must be a string.")

        transcript = transcript.strip()

        if not transcript or "\x00" in transcript:
            raise ValueError("The transcript is invalid.")

        self._state = VoiceState.IDLE
        self._pending.clear()
        self._authorized.clear()

        return transcript

    def stop(self) -> None:
        """Immediately stop this voice session and invalidate its tokens."""

        self._pending.clear()
        self._authorized.clear()
        self._state = VoiceState.STOPPED

    def reset(self) -> None:
        """Return a locally stopped voice controller to idle."""

        if self._policy.stopped:
            raise PermissionError("Resume the permission policy first.")

        if self._state is not VoiceState.STOPPED:
            raise RuntimeError("Only a stopped voice session can be reset.")

        self._pending.clear()
        self._authorized.clear()
        self._state = VoiceState.IDLE

    def emergency_stop(self) -> None:
        """Stop voice input and activate the global emergency stop."""

        self._pending.clear()
        self._authorized.clear()
        self._state = VoiceState.STOPPED
        self._policy.emergency_stop()

    def _result(
        self,
        decision: Decision,
        reason: str,
    ) -> VoiceResult:
        return VoiceResult(
            decision=decision,
            operation=VoiceOperation.START_LISTENING,
            state=self._state,
            reason=reason,
        )
