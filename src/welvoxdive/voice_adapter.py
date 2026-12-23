"""Abstract adapter for microphone and voice-input integrations.

Concrete microphone and speech-recognition drivers are implemented
separately. This module does not access hardware.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .voice_assistant import (
    VoiceAssistantController,
    VoiceOperation,
    VoiceRequest,
    VoiceResult,
)


class VoiceAdapter(ABC):
    """Execute approved voice-session requests."""

    def __init__(self, controller: VoiceAssistantController) -> None:
        if not isinstance(controller, VoiceAssistantController):
            raise TypeError(
                "controller must be a VoiceAssistantController."
            )

        self._controller = controller

    def start(self, result: VoiceResult) -> VoiceRequest:
        """Consume approval and start the microphone integration."""

        if not isinstance(result, VoiceResult):
            raise TypeError("result must be a VoiceResult.")

        if not result.approved:
            raise PermissionError(
                "An approved voice result is required."
            )

        if result.operation is not VoiceOperation.START_LISTENING:
            raise PermissionError("Unsupported voice operation.")

        if result.request is None:
            raise PermissionError("The approved request is missing.")

        request = self._controller.consume_authorization(
            result.authorization_token,
            result.operation,
        )

        if request != result.request:
            self._controller.stop()
            raise PermissionError("The authorization request does not match.")

        try:
            self._start_listening(request)
        except Exception:
            self._controller.stop()
            raise

        return request

    def stop(self) -> None:
        """Stop the microphone integration and invalidate session tokens."""

        try:
            self._stop_listening()
        finally:
            self._controller.stop()

    @abstractmethod
    def _start_listening(self, request: VoiceRequest) -> None:
        """Start the concrete microphone integration."""

    @abstractmethod
    def _stop_listening(self) -> None:
        """Stop the concrete microphone integration."""
