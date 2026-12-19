
"""Independent verification of workspace file mutations."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

from .filesystem import Workspace
from .providers.base import StepOutcome, StepRecord
from .verification import VerificationResult


class WorkspaceVerifier:
    """Verify completed workspace mutations against actual disk state.

    Writes are checked against the requested content hash.
    Deletes are checked for absence.
    Moves are checked for source absence and destination presence.

    This verifies resulting state; it is not an OS-level sandbox.
    """

    MUTATION_TOOLS = frozenset({
        "write_workspace_file",
        "move_workspace_file",
        "delete_workspace_file",
    })

    def __init__(self, workspace: Workspace) -> None:
        if not isinstance(workspace, Workspace):
            raise TypeError("workspace must be a Workspace.")
        self.workspace = workspace

    def verify(
        self,
        goal: str,
        steps: Sequence[StepRecord],
    ) -> VerificationResult:
        del goal

        required: list[str] = []
        completed: list[str] = []
        failed: list[str] = []

        for index, step in enumerate(steps, start=1):
            name = step.call.tool
            if name not in self.MUTATION_TOOLS:
                continue

            label = f"{name}#{index}"
            required.append(label)

            if step.outcome is not StepOutcome.DONE:
                failed.append(label)
                continue

            try:
                valid = self._verify_step(step)
            except (OSError, ValueError, TypeError):
                valid = False

            if valid:
                completed.append(label)
            else:
                failed.append(label)

        verified = not failed

        if verified:
            message = (
                "Workspace state verified."
                if required
                else "No workspace mutations required verification."
            )
        else:
            message = (
                "Workspace verification failed for: "
                + ", ".join(failed)
                + "."
            )

        return VerificationResult(
            verified=verified,
            required_tools=tuple(required),
            completed_tools=tuple(completed),
            missing_tools=(),
            failed_tools=tuple(failed),
            message=message,
        )

    def _verify_step(self, step: StepRecord) -> bool:
        name = step.call.tool
        params = step.call.params

        if name == "write_workspace_file":
            path_value = params.get("path")
            content = params.get("content")

            if not isinstance(path_value, str):
                return False
            if not isinstance(content, str):
                return False

            path = self.workspace.resolve(path_value)
            if not path.is_file():
                return False

            expected = hashlib.sha256(
                content.encode("utf-8")
            ).digest()

            actual = hashlib.sha256()
            with path.open("rb") as file:
                for chunk in iter(lambda: file.read(65536), b""):
                    actual.update(chunk)

            return actual.digest() == expected

        if name == "delete_workspace_file":
            path_value = params.get("path")
            if not isinstance(path_value, str):
                return False

            path = self.workspace.resolve(path_value)
            return not path.exists()

        if name == "move_workspace_file":
            source_value = params.get("source")
            destination_value = params.get("destination")

            if not isinstance(source_value, str):
                return False
            if not isinstance(destination_value, str):
                return False

            source = self.workspace.resolve(source_value)
            destination = self.workspace.resolve(destination_value)

            return (
                not source.exists()
                and destination.exists()
                and destination.is_file()
            )

        return False
