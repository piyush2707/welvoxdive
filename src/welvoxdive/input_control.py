"""Permission-controlled keyboard and mouse request management.

This module creates requests and authorizations. It does not directly
control the operating system.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from secrets import token_urlsafe

from .actions import Action, ActionKind
from .permissions import Decision, PermissionPolicy


class InputOperation(str, Enum):
    MOVE_MOUSE = "move_mouse"
    CLICK = "click"
    SCROLL = "scroll"
    TYPE_TEXT = "type_text"
    PRESS_KEY = "press_key"


@dataclass(frozen=True)
class InputRequest:
    """Validated input request awaiting authorization or execution."""

    operation: InputOperation
    action: Action
    x: int | None = None
    y: int | None = None
    button: str | None = None
    amount: int | None = None
    text: str | None = None
    key: str | None = None


@dataclass(frozen=True)
class InputResult:
    """Permission result for an input request."""

    decision: Decision
    operation: InputOperation
    reason: str
    authorization_token: str | None = None

    @property
    def approved(self) -> bool:
        return (
            self.decision is Decision.ALLOW
            and self.authorization_token is not None
        )


class InputController:
    """Validate, authorize, and track keyboard and mouse requests."""

    _KEY_PATTERN = re.compile(r"^[A-Za-z0-9_+-]{1,64}$")
    _BUTTONS = frozenset({"left", "right", "middle"})

    def __init__(self, permissions: PermissionPolicy) -> None:
        if not isinstance(permissions, PermissionPolicy):
            raise TypeError("permissions must be a PermissionPolicy.")

        self._permissions = permissions
        self._pending: dict[str, InputRequest] = {}
        self._authorized: dict[str, InputRequest] = {}

    def request_move_mouse(self, x: int, y: int) -> InputResult:
        self._validate_coordinate(x, "x")
        self._validate_coordinate(y, "y")

        return self._request(
            InputOperation.MOVE_MOUSE,
            ActionKind.MOVE_MOUSE,
            "Move the mouse pointer.",
            x=x,
            y=y,
        )

    def request_click(
        self,
        x: int,
        y: int,
        button: str = "left",
    ) -> InputResult:
        self._validate_coordinate(x, "x")
        self._validate_coordinate(y, "y")

        if button not in self._BUTTONS:
            raise ValueError("button must be left, right, or middle.")

        return self._request(
            InputOperation.CLICK,
            ActionKind.CLICK,
            "Click the desktop.",
            x=x,
            y=y,
            button=button,
        )

    def request_scroll(self, amount: int) -> InputResult:
        if (
            not isinstance(amount, int)
            or isinstance(amount, bool)
            or amount == 0
        ):
            raise ValueError("scroll amount must be a non-zero integer.")

        return self._request(
            InputOperation.SCROLL,
            ActionKind.SCROLL,
            "Scroll the desktop.",
            amount=amount,
        )

    def request_type_text(self, text: str) -> InputResult:
        if not isinstance(text, str) or not text or "\x00" in text:
            raise ValueError("text must be a non-empty string without nulls.")

        return self._request(
            InputOperation.TYPE_TEXT,
            ActionKind.TYPE_TEXT,
            "Type text into the active application.",
            text=text,
        )

    def request_press_key(self, key: str) -> InputResult:
        if (
            not isinstance(key, str)
            or not self._KEY_PATTERN.fullmatch(key)
        ):
            raise ValueError("key must be a valid key name.")

        return self._request(
            InputOperation.PRESS_KEY,
            ActionKind.PRESS_KEY,
            f"Press keyboard key: {key}.",
            key=key,
        )

    def approve(self, request_token: str) -> InputResult:
        """Approve a pending request after explicit user confirmation."""
        if not isinstance(request_token, str):
            raise TypeError("request_token must be a string.")

        request = self._pending.pop(request_token, None)

        if request is None:
            raise KeyError("Unknown or expired input request.")

        if self._permissions.stopped:
            return self._result(
                request,
                Decision.DENY,
                "Stopped by the user.",
            )

        return self._authorize(request, "Explicit user approval received.")

    def reject(self, request_token: str) -> InputResult:
        """Reject a pending request."""
        if not isinstance(request_token, str):
            raise TypeError("request_token must be a string.")

        request = self._pending.pop(request_token, None)

        if request is None:
            raise KeyError("Unknown or expired input request.")

        return self._result(
            request,
            Decision.DENY,
            "Rejected by the user.",
        )

    def consume_authorization(
        self,
        authorization_token: str,
        operation: InputOperation,
    ) -> InputRequest:
        """Consume a valid authorization exactly once."""
        if self._permissions.stopped:
            raise PermissionError("Input execution is stopped.")

        if not isinstance(authorization_token, str):
            raise TypeError("authorization_token must be a string.")

        request = self._authorized.get(authorization_token)

        if request is None:
            raise PermissionError("Invalid or already used authorization.")

        if request.operation is not operation:
            raise PermissionError("Authorization belongs to another operation.")

        del self._authorized[authorization_token]
        return request

    def _request(
        self,
        operation: InputOperation,
        kind: ActionKind,
        description: str,
        **values,
    ) -> InputResult:
        action = Action(
            kind=kind,
            description=description,
            params=dict(values),
        )

        request = InputRequest(
            operation=operation,
            action=action,
            **values,
        )

        verdict = self._permissions.check(action)

        if verdict.decision is Decision.DENY:
            return self._result(request, Decision.DENY, verdict.reason)

        if verdict.decision is Decision.ASK:
            request_token = token_urlsafe(32)
            self._pending[request_token] = request

            return self._result(
                request,
                Decision.ASK,
                verdict.reason,
                request_token,
            )

        return self._authorize(request, verdict.reason)

    def _authorize(
        self,
        request: InputRequest,
        reason: str,
    ) -> InputResult:
        token = token_urlsafe(32)
        self._authorized[token] = request

        return self._result(
            request,
            Decision.ALLOW,
            reason,
            token,
        )

    @staticmethod
    def _result(
        request: InputRequest,
        decision: Decision,
        reason: str,
        token: str | None = None,
    ) -> InputResult:
        return InputResult(
            decision=decision,
            operation=request.operation,
            reason=reason,
            authorization_token=token,
        )

    @staticmethod
    def _validate_coordinate(value: int, name: str) -> None:
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
        ):
            raise ValueError(f"{name} must be a non-negative integer.")
