"""Permission-controlled browser automation request management.

This module validates browser requests and issues authorization tokens.
It does not directly launch or control a browser.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from secrets import token_urlsafe
from urllib.parse import urlsplit

from .actions import Action, ActionKind
from .permissions import Decision, PermissionPolicy


class BrowserOperation(str, Enum):
    NAVIGATE = "navigate"
    INSPECT = "inspect"
    CLICK = "click"
    TYPE_TEXT = "type_text"


@dataclass(frozen=True)
class BrowserRequest:
    """A validated browser operation."""

    operation: BrowserOperation
    action: Action
    url: str | None = None
    selector: str | None = None
    text: str | None = None


@dataclass(frozen=True)
class BrowserResult:
    """Permission result for a browser operation."""

    decision: Decision
    operation: BrowserOperation
    reason: str
    authorization_token: str | None = None

    @property
    def approved(self) -> bool:
        return (
            self.decision is Decision.ALLOW
            and self.authorization_token is not None
        )


class BrowserAutomationController:
    """Validate, authorize, and track browser automation requests."""

    def __init__(self, permissions: PermissionPolicy) -> None:
        if not isinstance(permissions, PermissionPolicy):
            raise TypeError("permissions must be a PermissionPolicy.")

        self._permissions = permissions
        self._pending: dict[str, BrowserRequest] = {}
        self._authorized: dict[str, BrowserRequest] = {}

    def request_navigate(self, url: str) -> BrowserResult:
        """Request navigation to an HTTP or HTTPS URL."""
        self._validate_url(url)

        action = Action(
            kind=ActionKind.BROWSER_NAVIGATE,
            description="Navigate the browser to a website.",
            params={"url": url},
        )

        return self._request(
            BrowserOperation.NAVIGATE,
            action,
            url=url,
        )

    def request_inspect(
        self,
        selector: str | None = None,
    ) -> BrowserResult:
        """Request read-only inspection of the current page."""
        if selector is not None:
            self._validate_selector(selector)

        action = Action(
            kind=ActionKind.BROWSER_INSPECT,
            description="Inspect the current browser page.",
            params={"selector": selector},
        )

        return self._request(
            BrowserOperation.INSPECT,
            action,
            selector=selector,
        )

    def request_click(self, selector: str) -> BrowserResult:
        """Request a click on a page element."""
        self._validate_selector(selector)

        action = Action(
            kind=ActionKind.CLICK,
            description="Click an element on a webpage.",
            params={"selector": selector},
            after_untrusted_content=True,
        )

        return self._request(
            BrowserOperation.CLICK,
            action,
            selector=selector,
        )

    def request_type_text(
        self,
        selector: str,
        text: str,
    ) -> BrowserResult:
        """Request text entry into a page element."""
        self._validate_selector(selector)

        if not isinstance(text, str) or not text or "\x00" in text:
            raise ValueError("text must be non-empty text without null bytes.")

        if len(text) > 10000:
            raise ValueError("text exceeds the 10000 character limit.")

        action = Action(
            kind=ActionKind.TYPE_TEXT,
            description="Enter text into a webpage field.",
            params={"selector": selector},
            after_untrusted_content=True,
        )

        return self._request(
            BrowserOperation.TYPE_TEXT,
            action,
            selector=selector,
            text=text,
        )

    def approve(self, request_token: str) -> BrowserResult:
        """Approve a pending request after explicit user confirmation."""
        if not isinstance(request_token, str):
            raise TypeError("request_token must be a string.")

        request = self._pending.pop(request_token, None)

        if request is None:
            raise KeyError("Unknown or expired browser request.")

        if self._permissions.stopped:
            return self._result(
                request,
                Decision.DENY,
                "Stopped by the user.",
            )

        return self._authorize(
            request,
            "Explicit user approval received.",
        )

    def reject(self, request_token: str) -> BrowserResult:
        """Reject a pending browser request."""
        if not isinstance(request_token, str):
            raise TypeError("request_token must be a string.")

        request = self._pending.pop(request_token, None)

        if request is None:
            raise KeyError("Unknown or expired browser request.")

        return self._result(
            request,
            Decision.DENY,
            "Rejected by the user.",
        )

    def consume_authorization(
        self,
        authorization_token: str,
        operation: BrowserOperation,
    ) -> BrowserRequest:
        """Consume an authorization token exactly once."""
        if self._permissions.stopped:
            raise PermissionError("Browser execution is stopped.")

        if not isinstance(authorization_token, str):
            raise TypeError("authorization_token must be a string.")

        if not isinstance(operation, BrowserOperation):
            raise TypeError("operation must be a BrowserOperation.")

        request = self._authorized.get(authorization_token)

        if request is None:
            raise PermissionError(
                "Invalid or already used browser authorization."
            )

        if request.operation is not operation:
            raise PermissionError(
                "Authorization belongs to another browser operation."
            )

        del self._authorized[authorization_token]
        return request

    def _request(
        self,
        operation: BrowserOperation,
        action: Action,
        **values,
    ) -> BrowserResult:
        request = BrowserRequest(
            operation=operation,
            action=action,
            **values,
        )

        verdict = self._permissions.check(action)

        if verdict.decision is Decision.DENY:
            return self._result(
                request,
                Decision.DENY,
                verdict.reason,
            )

        if verdict.decision is Decision.ASK:
            token = token_urlsafe(32)
            self._pending[token] = request

            return self._result(
                request,
                Decision.ASK,
                verdict.reason,
                token,
            )

        return self._authorize(request, verdict.reason)

    def _authorize(
        self,
        request: BrowserRequest,
        reason: str,
    ) -> BrowserResult:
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
        request: BrowserRequest,
        decision: Decision,
        reason: str,
        token: str | None = None,
    ) -> BrowserResult:
        return BrowserResult(
            decision=decision,
            operation=request.operation,
            reason=reason,
            authorization_token=token,
        )

    @staticmethod
    def _validate_url(url: str) -> None:
        if not isinstance(url, str) or not url.strip():
            raise ValueError("A website URL is required.")

        if len(url) > 2048:
            raise ValueError("URL exceeds the 2048 character limit.")

        try:
            parsed = urlsplit(url)
            hostname = parsed.hostname
            parsed.port
        except ValueError:
            raise ValueError("The website URL is invalid.") from None

        if parsed.scheme not in {"http", "https"}:
            raise ValueError("Only HTTP and HTTPS URLs are supported.")

        if not hostname:
            raise ValueError("The website URL must include a hostname.")

        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URLs containing embedded credentials are forbidden.")

    @staticmethod
    def _validate_selector(selector: str) -> None:
        if (
            not isinstance(selector, str)
            or not selector.strip()
            or len(selector) > 1000
            or "\x00" in selector
        ):
            raise ValueError("A valid page selector is required.")
