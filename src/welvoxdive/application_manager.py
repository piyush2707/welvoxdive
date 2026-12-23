
"""Permission-controlled application management."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from secrets import token_urlsafe

from .actions import Action, ActionKind
from .applications import AppSpec, ApplicationCatalog
from .permissions import Decision, PermissionPolicy


class ApplicationOperation(str, Enum):
    OPEN = "open"
    CLOSE = "close"


@dataclass(frozen=True)
class ApplicationRequest:
    """A permission-checked application operation awaiting execution."""

    operation: ApplicationOperation
    app: AppSpec
    action: Action
    authorization_token: str


@dataclass(frozen=True)
class ApplicationResult:
    """Result returned after checking an application request."""

    decision: Decision
    operation: ApplicationOperation
    app_id: str
    reason: str
    authorization_token: str | None = None

    @property
    def approved(self) -> bool:
        return (
            self.decision is Decision.ALLOW
            and self.authorization_token is not None
        )


class ApplicationManager:
    """Create and authorize requests for registered applications."""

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
        self._pending: dict[str, ApplicationRequest] = {}
        self._authorized: dict[str, ApplicationRequest] = {}

    def request_open(self, app_id: str) -> ApplicationResult:
        """Request permission to open a registered application."""
        app = self._catalog.get(app_id)

        action = Action(
            kind=ActionKind.OPEN_APP,
            description=f"Open application: {app.display_name}",
            params={"app_id": app.app_id},
        )

        return self._authorize(ApplicationOperation.OPEN, app, action)

    def request_close(self, app_id: str) -> ApplicationResult:
        """Request permission to close a registered application."""
        app = self._catalog.get(app_id)

        action = Action(
            kind=ActionKind.CLOSE_APP,
            description=f"Close application: {app.display_name}",
            params={"app_id": app.app_id},
        )

        return self._authorize(ApplicationOperation.CLOSE, app, action)

    def approve(self, authorization_token: str) -> ApplicationResult:
        """Approve a pending request after explicit user confirmation."""
        if not isinstance(authorization_token, str):
            raise TypeError("authorization_token must be a string.")

        request = self._pending.pop(authorization_token, None)

        if request is None:
            raise KeyError("Unknown or expired application request.")

        if self._permissions.stopped:
            return self._result(
                request,
                Decision.DENY,
                "Stopped by the user.",
            )

        token = token_urlsafe(32)
        approved_request = ApplicationRequest(
            operation=request.operation,
            app=request.app,
            action=request.action,
            authorization_token=token,
        )
        self._authorized[token] = approved_request

        return self._result(
            approved_request,
            Decision.ALLOW,
            "Explicit user approval received.",
            token,
        )

    def reject(self, authorization_token: str) -> ApplicationResult:
        """Reject a pending application request."""
        if not isinstance(authorization_token, str):
            raise TypeError("authorization_token must be a string.")

        request = self._pending.pop(authorization_token, None)

        if request is None:
            raise KeyError("Unknown or expired application request.")

        return self._result(
            request,
            Decision.DENY,
            "Rejected by the user.",
        )

    def consume_authorization(
        self,
        authorization_token: str,
        app_id: str,
        operation: ApplicationOperation,
    ) -> ApplicationRequest:
        """Consume a valid authorization exactly once."""
        if self._permissions.stopped:
            raise PermissionError("Application execution is stopped.")

        request = self._authorized.get(authorization_token)

        if request is None:
            raise PermissionError("Invalid or already used authorization.")

        if request.app.app_id != app_id:
            raise PermissionError("Authorization belongs to another application.")

        if request.operation is not operation:
            raise PermissionError("Authorization belongs to another operation.")

        del self._authorized[authorization_token]

        return request

    def _authorize(
        self,
        operation: ApplicationOperation,
        app: AppSpec,
        action: Action,
    ) -> ApplicationResult:
        verdict = self._permissions.check(action)

        if verdict.decision is Decision.DENY:
            return ApplicationResult(
                decision=Decision.DENY,
                operation=operation,
                app_id=app.app_id,
                reason=verdict.reason,
            )

        if verdict.decision is Decision.ASK:
            token = token_urlsafe(32)
            request = ApplicationRequest(
                operation=operation,
                app=app,
                action=action,
                authorization_token=token,
            )
            self._pending[token] = request

            return self._result(
                request,
                Decision.ASK,
                verdict.reason,
                token,
            )

        token = token_urlsafe(32)
        request = ApplicationRequest(
            operation=operation,
            app=app,
            action=action,
            authorization_token=token,
        )
        self._authorized[token] = request

        return self._result(
            request,
            Decision.ALLOW,
            verdict.reason,
            token,
        )

    @staticmethod
    def _result(
        request: ApplicationRequest,
        decision: Decision,
        reason: str,
        token: str | None = None,
    ) -> ApplicationResult:
        return ApplicationResult(
            decision=decision,
            operation=request.operation,
            app_id=request.app.app_id,
            reason=reason,
            authorization_token=token,
        )
