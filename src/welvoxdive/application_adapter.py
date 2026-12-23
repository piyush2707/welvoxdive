
"""Secure adapter interface for desktop application operations."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .applications import AppSpec
from .application_manager import (
    ApplicationManager,
    ApplicationOperation,
    ApplicationResult,
)
from .permissions import Decision


class ApplicationAdapter(ABC):
    """Execute operations using manager-issued authorization tokens."""

    def __init__(self, manager: ApplicationManager) -> None:
        if not isinstance(manager, ApplicationManager):
            raise TypeError("manager must be an ApplicationManager.")

        self._manager = manager

    def execute(
        self,
        app: AppSpec,
        result: ApplicationResult,
    ) -> None:
        """Execute an operation using a valid, single-use authorization."""
        if not isinstance(app, AppSpec):
            raise TypeError("app must be an AppSpec.")

        if not isinstance(result, ApplicationResult):
            raise TypeError("result must be an ApplicationResult.")

        if result.decision is not Decision.ALLOW:
            raise PermissionError(
                "Application operation has not been authorized."
            )

        if result.authorization_token is None:
            raise PermissionError(
                "A valid authorization token is required."
            )

        if result.app_id != app.app_id:
            raise ValueError(
                "Authorization does not match the application."
            )

        self._manager.consume_authorization(
            authorization_token=result.authorization_token,
            app_id=app.app_id,
            operation=result.operation,
        )

        if result.operation is ApplicationOperation.OPEN:
            self.launch(app)
            return

        if result.operation is ApplicationOperation.CLOSE:
            self.close(app)
            return

        raise ValueError("Unsupported application operation.")

    @abstractmethod
    def launch(self, app: AppSpec) -> None:
        """Launch an authorized application."""

    @abstractmethod
    def close(self, app: AppSpec) -> None:
        """Close an authorized application."""
