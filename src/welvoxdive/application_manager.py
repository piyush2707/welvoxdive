
"""Permission-controlled application management.

This module coordinates application requests but never launches or terminates
processes directly. Actual execution belongs to a separate desktop adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .actions import Action, ActionKind
from .applications import AppSpec, ApplicationCatalog
from .permissions import Decision, PermissionPolicy


class ApplicationOperation(str, Enum):
    OPEN = "open"
    CLOSE = "close"


@dataclass(frozen=True)
class ApplicationRequest:
    """A request to open or close a registered application."""

    operation: ApplicationOperation
    app: AppSpec
    action: Action


@dataclass(frozen=True)
class ApplicationResult:
    """Result of validating and authorizing an application request."""

    decision: Decision
    operation: ApplicationOperation
    app_id: str
    reason: str

    @property
    def approved(self) -> bool:
        """Whether the permission policy allowed execution immediately."""
        return self.decision is Decision.ALLOW


class ApplicationManager:
    """Create permission-checked requests for registered applications."""

    def __init__(
        self,
        catalog: ApplicationCatalog,
        permissions: PermissionPolicy,
    ) -> None:
        if not isinstance(catalog, ApplicationCatalog):
            raise TypeError("catalog must be an ApplicationCatalog.")

        if not isinstance(permissions, PermissionPolicy):
            raise TypeError("permissions must be a PermissionPolicy.")

        self._catalog = catalog
        self._permissions = permissions

    def request_open(self, app_id: str) -> ApplicationResult:
        """Request permission to open a registered application."""
        app = self._catalog.get(app_id)

        action = Action(
            kind=ActionKind.OPEN_APP,
            description=f"Open application: {app.display_name}",
            params={"app_id": app.app_id},
        )

        return self._authorize(
            ApplicationOperation.OPEN,
            app,
            action,
        )

    def request_close(self, app_id: str) -> ApplicationResult:
        """Request permission to close a registered application."""
        app = self._catalog.get(app_id)

        action = Action(
            kind=ActionKind.CLOSE_APP,
            description=f"Close application: {app.display_name}",
            params={"app_id": app.app_id},
        )

        return self._authorize(
            ApplicationOperation.CLOSE,
            app,
            action,
        )

    def _authorize(
        self,
        operation: ApplicationOperation,
        app: AppSpec,
        action: Action,
    ) -> ApplicationResult:
        """Check permissions and return a result without executing anything."""
        verdict = self._permissions.check(action)

        return ApplicationResult(
            decision=verdict.decision,
            operation=operation,
            app_id=app.app_id,
            reason=verdict.reason,
        )
