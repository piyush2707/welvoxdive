"""Permission-controlled file reading and directory inspection."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from secrets import token_urlsafe

from .actions import Action, ActionKind
from .filesystem import Workspace, WorkspaceError
from .permissions import Decision, PermissionPolicy


class FileOperation(str, Enum):
    READ_TEXT = "read_text"
    LIST_DIRECTORY = "list_directory"


@dataclass(frozen=True)
class FileRequest:
    """A validated file operation awaiting authorization or execution."""

    operation: FileOperation
    path: str


@dataclass(frozen=True)
class FileResult:
    """Permission result for a file operation."""

    decision: Decision
    operation: FileOperation
    path: str
    reason: str
    authorization_token: str | None = None

    @property
    def approved(self) -> bool:
        return (
            self.decision is Decision.ALLOW
            and self.authorization_token is not None
        )


class FileIntelligenceManager:
    """Authorize file reading and directory inspection requests."""

    def __init__(
        self,
        workspace: Workspace,
        permissions: PermissionPolicy,
    ) -> None:
        if not isinstance(workspace, Workspace):
            raise TypeError("workspace must be a Workspace.")

        if not isinstance(permissions, PermissionPolicy):
            raise TypeError("permissions must be a PermissionPolicy.")

        self._workspace = workspace
        self._permissions = permissions
        self._pending: dict[str, FileRequest] = {}
        self._authorized: dict[str, FileRequest] = {}

    def request_read(self, path: str) -> FileResult:
        """Request permission to read a UTF-8 text file."""
        self._validate_path(path)
        self._workspace.resolve(path)

        return self._request(
            FileOperation.READ_TEXT,
            path,
            "Read a file inside the configured workspace.",
        )

    def request_list_directory(self, path: str = ".") -> FileResult:
        """Request permission to inspect a workspace directory."""
        self._validate_path(path)

        if path != ".":
            self._workspace.resolve(path)

        return self._request(
            FileOperation.LIST_DIRECTORY,
            path,
            "Inspect a directory inside the configured workspace.",
        )

    def approve(self, request_token: str) -> FileResult:
        """Approve a pending request after explicit user confirmation."""
        if not isinstance(request_token, str):
            raise TypeError("request_token must be a string.")

        request = self._pending.pop(request_token, None)

        if request is None:
            raise KeyError("Unknown or expired file request.")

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

    def reject(self, request_token: str) -> FileResult:
        """Reject a pending file request."""
        if not isinstance(request_token, str):
            raise TypeError("request_token must be a string.")

        request = self._pending.pop(request_token, None)

        if request is None:
            raise KeyError("Unknown or expired file request.")

        return self._result(
            request,
            Decision.DENY,
            "Rejected by the user.",
        )

    def consume_authorization(
        self,
        authorization_token: str,
        operation: FileOperation,
        path: str,
    ) -> FileRequest:
        """Consume an authorization exactly once."""
        if self._permissions.stopped:
            raise PermissionError("File access is stopped.")

        if not isinstance(authorization_token, str):
            raise TypeError("authorization_token must be a string.")

        request = self._authorized.get(authorization_token)

        if request is None:
            raise PermissionError(
                "Invalid or already used authorization."
            )

        if request.operation is not operation:
            raise PermissionError(
                "Authorization belongs to another file operation."
            )

        if request.path != path:
            raise PermissionError(
                "Authorization belongs to another file path."
            )

        del self._authorized[authorization_token]
        return request

    def _request(
        self,
        operation: FileOperation,
        path: str,
        description: str,
    ) -> FileResult:
        request = FileRequest(
            operation=operation,
            path=path,
        )

        action = Action(
            kind=ActionKind.READ_FILE,
            description=description,
            params={
                "operation": operation.value,
                "path": path,
            },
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
        request: FileRequest,
        reason: str,
    ) -> FileResult:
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
        request: FileRequest,
        decision: Decision,
        reason: str,
        token: str | None = None,
    ) -> FileResult:
        return FileResult(
            decision=decision,
            operation=request.operation,
            path=request.path,
            reason=reason,
            authorization_token=token,
        )

    @staticmethod
    def _validate_path(path: str) -> None:
        if not isinstance(path, str) or not path.strip():
            raise WorkspaceError("A valid workspace path is required.")


class FileIntelligenceAdapter:
    """Execute file operations using manager-issued authorizations."""

    def __init__(
        self,
        manager: FileIntelligenceManager,
        workspace: Workspace,
    ) -> None:
        if not isinstance(manager, FileIntelligenceManager):
            raise TypeError(
                "manager must be a FileIntelligenceManager."
            )

        if not isinstance(workspace, Workspace):
            raise TypeError("workspace must be a Workspace.")

        if manager._workspace is not workspace:
            raise ValueError(
                "Manager and adapter must use the same workspace."
            )

        self._manager = manager
        self._workspace = workspace

    def execute(self, result: FileResult) -> str:
        """Execute one approved file operation."""
        if not isinstance(result, FileResult):
            raise TypeError("result must be a FileResult.")

        if result.decision is not Decision.ALLOW:
            raise PermissionError(
                "File operation has not been approved."
            )

        if result.authorization_token is None:
            raise PermissionError(
                "A valid authorization token is required."
            )

        request = self._manager.consume_authorization(
            result.authorization_token,
            result.operation,
            result.path,
        )

        if request.operation is FileOperation.READ_TEXT:
            return self._workspace.read_text(request.path)

        if request.operation is FileOperation.LIST_DIRECTORY:
            return self._workspace.list_directory(request.path)

        raise ValueError("Unsupported file operation.")
