"""Secure adapter interface for browser automation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from .browser_automation import (
    BrowserAutomationController,
    BrowserOperation,
    BrowserResult,
)
from .permissions import Decision


class BrowserAdapter(ABC):
    """Execute browser requests using controller-issued authorizations."""

    def __init__(
        self,
        controller: BrowserAutomationController,
    ) -> None:
        if not isinstance(controller, BrowserAutomationController):
            raise TypeError(
                "controller must be a BrowserAutomationController."
            )

        self._controller = controller

    def execute(self, result: BrowserResult) -> Any:
        """Execute one authorized browser request."""
        if not isinstance(result, BrowserResult):
            raise TypeError("result must be a BrowserResult.")

        if result.decision is not Decision.ALLOW:
            raise PermissionError("Browser operation has not been approved.")

        if result.authorization_token is None:
            raise PermissionError("A valid authorization token is required.")

        request = self._controller.consume_authorization(
            result.authorization_token,
            result.operation,
        )

        if request.operation is BrowserOperation.NAVIGATE:
            return self.navigate(request.url)

        if request.operation is BrowserOperation.INSPECT:
            return self.inspect(request.selector)

        if request.operation is BrowserOperation.CLICK:
            return self.click(request.selector)

        if request.operation is BrowserOperation.TYPE_TEXT:
            return self.type_text(request.selector, request.text)

        raise ValueError("Unsupported browser operation.")

    @abstractmethod
    def navigate(self, url: str) -> Any:
        """Navigate to the approved URL."""

    @abstractmethod
    def inspect(self, selector: str | None) -> Any:
        """Read page information without executing page instructions."""

    @abstractmethod
    def click(self, selector: str) -> Any:
        """Click the approved page element."""

    @abstractmethod
    def type_text(self, selector: str, text: str) -> Any:
        """Enter the approved text into the selected page element."""
