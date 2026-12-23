"""Permission-controlled clipboard operations.

This module provides approval and adapter interfaces.
It does not access the operating-system clipboard itself.
"""

from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .actions import Action, ActionKind
from .desktop_runtime import DesktopRuntime, RuntimeState
from .permissions import Decision, PermissionPolicy


class ClipboardOperation(str, Enum):
    READ = "read"
    WRITE = "write"


@dataclass(frozen=True)
class ClipboardRequest:
    """A requested clipboard operation."""

    operation: ClipboardOperation
    text: Optional[str] = None


@dataclass(frozen=True)
class ClipboardResult:
    """Permission decision for a clipboard request."""

    decision: Decision
    operation: ClipboardOperation
    reason: str
    authorization_token: Optional[str] = None
    request: Optional[ClipboardRequest] = None

    @property
    def approved(self) -> bool:
        return (
            self.decision is Decision.ALLOW
            and self.authorization_token is not None
        )


class ClipboardController:
    """Manage explicit approval and single-use clipboard authorizations."""

    MAX_TEXT_LENGTH = 1_000_000

    def __init__(self, policy: PermissionPolicy) -> None:
        if not isinstance(policy, PermissionPolicy):
            raise TypeError("policy must be a PermissionPolicy.")

        self._policy = policy
        self._pending: dict[str, ClipboardRequest] = {}
        self._authorized: dict[str, ClipboardRequest] = {}

    def request_read(self) -> ClipboardResult:
        """Request approval to read clipboard contents."""

        return self._request(
            ClipboardRequest(ClipboardOperation.READ),
            ActionKind.CLIPBOARD_READ,
            "Read clipboard contents.",
        )

    def request_write(self, text: str) -> ClipboardResult:
        """Request approval to replace clipboard contents."""

        if not isinstance(text, str):
            raise TypeError("Clipboard text must be a string.")

        if "\x00" in text or len(text) > self.MAX_TEXT_LENGTH:
            raise ValueError("Clipboard text is invalid or too large.")

        return self._request(
            ClipboardRequest(ClipboardOperation.WRITE, text),
            ActionKind.CLIPBOARD_WRITE,
            "Write text to the clipboard.",
        )

    def _request(
        self,
        request: ClipboardRequest,
        kind: ActionKind,
        description: str,
    ) -> ClipboardResult:
        verdict = self._policy.check(Action(kind, description))

        if verdict.decision is not Decision.ASK:
            return ClipboardResult(
                decision=verdict.decision,
                operation=request.operation,
                reason=verdict.reason,
                request=request,
            )

        token = secrets.token_urlsafe(32)
        self._pending[token] = request

        return ClipboardResult(
            decision=Decision.ASK,
            operation=request.operation,
            reason=verdict.reason,
            authorization_token=token,
            request=request,
        )

    def approve(self, token: str) -> ClipboardResult:
        """Approve one pending clipboard request."""

        if not isinstance(token, str) or not token:
            raise ValueError("An approval token is required.")

        if self._policy.stopped:
            raise PermissionError("The system is emergency-stopped.")

        request = self._pending.get(token)

        if request is None:
            raise KeyError("Unknown or expired clipboard request.")

        kind = (
            ActionKind.CLIPBOARD_READ
            if request.operation is ClipboardOperation.READ
            else ActionKind.CLIPBOARD_WRITE
        )

        verdict = self._policy.check(
            Action(kind, "Confirm clipboard access.")
        )

        if verdict.decision is not Decision.ASK:
            raise PermissionError(verdict.reason)

        del self._pending[token]

        authorization = secrets.token_urlsafe(32)
        self._authorized[authorization] = request

        return ClipboardResult(
            decision=Decision.ALLOW,
            operation=request.operation,
            reason="Clipboard access was approved.",
            authorization_token=authorization,
            request=request,
        )

    def reject(self, token: str) -> ClipboardResult:
        """Reject a pending clipboard request."""

        if not isinstance(token, str) or not token:
            raise ValueError("A rejection token is required.")

        request = self._pending.pop(token, None)

        if request is None:
            raise KeyError("Unknown or expired clipboard request.")

        return ClipboardResult(
            decision=Decision.DENY,
            operation=request.operation,
            reason="The user rejected clipboard access.",
            request=request,
        )

    def consume_authorization(
        self,
        token: str,
        operation: ClipboardOperation,
    ) -> ClipboardRequest:
        """Consume one matching authorization exactly once."""

        if not isinstance(token, str) or not token:
            raise PermissionError("A valid authorization token is required.")

        if not isinstance(operation, ClipboardOperation):
            raise TypeError("operation must be a ClipboardOperation.")

        if self._policy.stopped:
            raise PermissionError("The system is emergency-stopped.")

        request = self._authorized.get(token)

        if request is None:
            raise PermissionError("Invalid or already used authorization.")

        if request.operation is not operation:
            raise PermissionError("Clipboard operation mismatch.")

        del self._authorized[token]
        return request


class ClipboardAdapter(ABC):
    """Execute clipboard operations after consuming controller approval."""

    def __init__(
        self,
        runtime: DesktopRuntime,
        controller: ClipboardController,
    ) -> None:
        if not isinstance(runtime, DesktopRuntime):
            raise TypeError("runtime must be a DesktopRuntime.")

        if not isinstance(controller, ClipboardController):
            raise TypeError("controller must be a ClipboardController.")

        self._runtime = runtime
        self._controller = controller

    def read(self, result: ClipboardResult) -> str:
        """Read clipboard text using a matching approved request."""

        request = self._consume(result, ClipboardOperation.READ)

        value = self._read_clipboard()

        if not isinstance(value, str):
            raise TypeError("_read_clipboard must return a string.")

        return value

    def write(self, result: ClipboardResult) -> None:
        """Write clipboard text using a matching approved request."""

        request = self._consume(result, ClipboardOperation.WRITE)

        if request.text is None:
            raise PermissionError("The approved clipboard text is missing.")

        self._write_clipboard(request.text)

    def _consume(
        self,
        result: ClipboardResult,
        operation: ClipboardOperation,
    ) -> ClipboardRequest:
        if not isinstance(result, ClipboardResult):
            raise TypeError("result must be a ClipboardResult.")

        if not result.approved:
            raise PermissionError("An approved clipboard result is required.")

        if result.operation is not operation or result.request is None:
            raise PermissionError("The clipboard request does not match.")

        if self._runtime.state is not RuntimeState.RUNNING:
            raise RuntimeError("The desktop runtime must be running.")

        request = self._controller.consume_authorization(
            result.authorization_token,
            operation,
        )

        if request != result.request:
            raise PermissionError("The authorization request does not match.")

        return request

    @abstractmethod
    def _read_clipboard(self) -> str:
        """Read text from a future platform-specific clipboard driver."""

    @abstractmethod
    def _write_clipboard(self, text: str) -> None:
        """Write text using a future platform-specific clipboard driver."""result.request
