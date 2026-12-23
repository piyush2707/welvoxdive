"""Secure adapter interface for keyboard and mouse execution."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .input_control import (
    InputController,
    InputOperation,
    InputResult,
)
from .permissions import Decision


class InputAdapter(ABC):
    """Execute input requests using controller-issued authorizations."""

    def __init__(self, controller: InputController) -> None:
        if not isinstance(controller, InputController):
            raise TypeError("controller must be an InputController.")

        self._controller = controller

    def execute(self, result: InputResult) -> None:
        """Execute one authorized input request."""
        if not isinstance(result, InputResult):
            raise TypeError("result must be an InputResult.")

        if result.decision is not Decision.ALLOW:
            raise PermissionError("Input operation has not been approved.")

        if result.authorization_token is None:
            raise PermissionError("A valid authorization token is required.")

        request = self._controller.consume_authorization(
            result.authorization_token,
            result.operation,
        )

        if request.operation is InputOperation.MOVE_MOUSE:
            self.move_mouse(request.x, request.y)
        elif request.operation is InputOperation.CLICK:
            self.click(request.x, request.y, request.button)
        elif request.operation is InputOperation.SCROLL:
            self.scroll(request.amount)
        elif request.operation is InputOperation.TYPE_TEXT:
            self.type_text(request.text)
        elif request.operation is InputOperation.PRESS_KEY:
            self.press_key(request.key)
        else:
            raise ValueError("Unsupported input operation.")

    @abstractmethod
    def move_mouse(self, x: int, y: int) -> None:
        """Move the pointer to the requested screen coordinates."""

    @abstractmethod
    def click(self, x: int, y: int, button: str) -> None:
        """Click at the requested screen coordinates."""

    @abstractmethod
    def scroll(self, amount: int) -> None:
        """Scroll by the requested amount."""

    @abstractmethod
    def type_text(self, text: str) -> None:
        """Type the approved text into the active application."""

    @abstractmethod
    def press_key(self, key: str) -> None:
        """Press the approved keyboard key."""
