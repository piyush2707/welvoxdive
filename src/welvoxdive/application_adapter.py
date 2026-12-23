
"""Safe adapter interface for desktop application operations.

Platform-specific adapters will implement the actual operating-system
integration. This base class only dispatches authorized requests.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .applications import AppSpec
from .application_manager import (
    ApplicationOperation,
    ApplicationResult,
)
from .permissions import Decision


class ApplicationAdapter(ABC):
    """Base interface for permission-checked application execution."""

    def execute(
        self,
        app: AppSpec,
        result: ApplicationResult,
    ) -> None:
        """Execute an application operation only when it is authorized."""
        if not isinstance(app, AppSpec):
            raise TypeError("app must be an AppSpec.")

        if not isinstance(result, ApplicationResult):
            raise TypeError("result must be an ApplicationResult.")

        if result.app_id != app.app_id:
            raise ValueError("Authorization does not match the application.")

        if result.decision is not Decision.ALLOW:
            raise PermissionError(
                "Application operation has not been authorized."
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
