"""Independent verification of final workspace state after mutations."""

from __future__ import annotations

import hashlib
import re
from typing import Sequence

from .filesystem import Workspace, WorkspaceError
from .providers.base import StepOutcome, StepRecord
from .verification import VerificationResult


_MOVE_HASH = re.compile(r"\(sha256:([0-9a-f]{64})\)\.$")


class WorkspaceVerifier:
    """Verify the final disk state after a sequence of workspace mutations.

    Successful writes establish expected content hashes. Moves carry forward
    the source hash reported by the workspace move operation. Deletes establish
    expected absence. Later operations update earlier expectations.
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
        expected: dict[str, str | None] = {}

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
                self._record_expected_state(step, expected)
            except (OSError, ValueError, TypeError, WorkspaceError):
                failed.append(label)

        # Verify each affected path once, using its final expected state.
        for path_value, expected_hash in expected.items():
            try:
                path = self.workspace.resolve(path_value)

                if expected_hash is None:
                    valid = not path.exists()
                elif not path.is_file():
                    valid = False
                else:
                    valid = self._file_hash(path) == expected_hash

            except (OSError, ValueError, TypeError, WorkspaceError):
                valid = False

            if not valid:
                failed.append(f"final-state:{path_value}")

        verified = not failed

        if verified:
            message = (
                "Workspace state verified across all mutations."
                if required
                else "No workspace mutations required verification."
            )
        else:
            message = (
                "Workspace verification failed for: "
                + ", ".join(failed)
                + "."
            )

        # Each completed operation is accounted for if its expected state
        # could be recorded. Final-state failures are reported separately.
        completed = [
            label for label in required
            if label not in failed
        ]

        return VerificationResult(
            verified=verified,
            required_tools=tuple(required),
            completed_tools=tuple(completed),
            missing_tools=(),
            failed_tools=tuple(failed),
            message=message,
        )

    def _record_expected_state(
        self,
        step: StepRecord,
        expected: dict[str, str | None],
    ) -> None:
        name = step.call.tool
        params = step.call.params

        if name == "write_workspace_file":
            path_value = params.get("path")
            content = params.get("content")

            if not isinstance(path_value, str):
                raise ValueError("Invalid write path.")
            if not isinstance(content, str):
                raise ValueError("Invalid write content.")

            self.workspace.resolve(path_value)
            expected[path_value] = hashlib.sha256(
                content.encode("utf-8")
            ).hexdigest()
            return

        if name == "delete_workspace_file":
            path_value = params.get("path")

            if not isinstance(path_value, str):
                raise ValueError("Invalid delete path.")

            self.workspace.resolve(path_value)
            expected[path_value] = None
            return

        if name == "move_workspace_file":
            source_value = params.get("source")
            destination_value = params.get("destination")

            if not isinstance(source_value, str):
                raise ValueError("Invalid move source.")
            if not isinstance(destination_value, str):
                raise ValueError("Invalid move destination.")

            self.workspace.resolve(source_value)
            self.workspace.resolve(destination_value)

            match = _MOVE_HASH.search(step.output)
            if match is None:
                raise ValueError("Move result did not include a content hash.")

            source_hash = expected.get(source_value)

            # If the source was not written earlier in this run, the move
            # operation's recorded digest becomes the expected destination hash.
            if source_hash is not None and source_hash != match.group(1):
                raise ValueError("Move content hash does not match prior state.")

            expected[source_value] = None
            expected[destination_value] = match.group(1)
            return

        raise ValueError("Unsupported workspace mutation.")

    @staticmethod
    def _file_hash(path) -> str:
        digest = hashlib.sha256()

        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(65536), b""):
                digest.update(chunk)

        return digest.hexdigest()
