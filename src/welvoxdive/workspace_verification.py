
"""Independent verification of final workspace state after mutations."""

from __future__ import annotations

import hashlib
import re
from typing import Sequence

from .filesystem import Workspace, WorkspaceError
from .providers.base import StepOutcome, StepRecord
from .verification import VerificationResult


_HASH_PATTERN = re.compile(r"\(sha256:([0-9a-f]{64})\)\.$")


class WorkspaceVerifier:
    """Verify final disk state after workspace mutations."""

    MUTATION_TOOLS = frozenset({
        "write_workspace_file",
        "copy_workspace_file",
        "move_workspace_file",
        "delete_workspace_file",
        "create_workspace_directory",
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
        failed: list[str] = []
        expected: dict[str, str | None] = {}
        expected_directories: set[str] = set()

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
                self._record_expected_state(
                    step,
                    expected,
                    expected_directories,
                )
            except (OSError, ValueError, TypeError, WorkspaceError):
                failed.append(label)

        # Verify final file states.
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

        # Verify directories independently.
        for path_value in expected_directories:
            try:
                path = self.workspace.resolve(path_value)
                valid = path.exists() and path.is_dir()
            except (OSError, ValueError, TypeError, WorkspaceError):
                valid = False

            if not valid:
                failed.append(f"final-directory:{path_value}")

        completed = [
            label for label in required
            if label not in failed
        ]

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
        expected_directories: set[str],
    ) -> None:
        name = step.call.tool
        params = step.call.params

        if name == "create_workspace_directory":
            path_value = params.get("path")

            if not isinstance(path_value, str):
                raise ValueError("Invalid directory path.")

            self.workspace.resolve(path_value)
            expected_directories.add(path_value)
            return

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

        if name in {"copy_workspace_file", "move_workspace_file"}:
            source = params.get("source")
            destination = params.get("destination")

            if not isinstance(source, str):
                raise ValueError("Invalid source path.")
            if not isinstance(destination, str):
                raise ValueError("Invalid destination path.")

            self.workspace.resolve(source)
            self.workspace.resolve(destination)

            match = _HASH_PATTERN.search(step.output)

            if match is None:
                raise ValueError("Operation result did not include a content hash.")

            actual_hash = match.group(1)
            previous_hash = expected.get(source)

            if previous_hash is not None and previous_hash != actual_hash:
                raise ValueError("Operation hash does not match expected source.")

            expected[destination] = actual_hash

            if name == "move_workspace_file":
                expected[source] = None
            elif source not in expected:
                expected[source] = actual_hash

            return

        raise ValueError("Unsupported workspace mutation.")

    @staticmethod
    def _file_hash(path) -> str:
        digest = hashlib.sha256()

        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(65536), b""):
                digest.update(chunk)

        return digest.hexdigest()
