"""Evidence-based task verification.

This first verifier checks whether explicitly required tools completed
successfully. It does not assume that an AI's final answer is proof.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from .providers.base import StepOutcome, StepRecord


@dataclass(frozen=True)
class VerificationResult:
    """The result of checking a task's recorded evidence."""

    verified: bool
    required_tools: tuple[str, ...]
    completed_tools: tuple[str, ...]
    missing_tools: tuple[str, ...]
    failed_tools: tuple[str, ...]
    message: str


class TaskVerifier(Protocol):
    """Interface for task-verification strategies."""

    def verify(
        self,
        goal: str,
        steps: Sequence[StepRecord],
    ) -> VerificationResult:
        ...


class RequiredToolsVerifier:
    """Verify that every required tool has at least one successful run."""

    def __init__(self, required_tools: Sequence[str]) -> None:
        names = tuple(dict.fromkeys(name.strip() for name in required_tools))

        if not names:
            raise ValueError("At least one required tool must be specified.")

        if any(not name for name in names):
            raise ValueError("Required tool names cannot be empty.")

        self._required_tools = names

    def verify(
        self,
        goal: str,
        steps: Sequence[StepRecord],
    ) -> VerificationResult:
        del goal  # Reserved for future goal-aware verification.

        completed = {
            step.call.tool
            for step in steps
            if step.outcome is StepOutcome.DONE
        }

        attempted = {step.call.tool for step in steps}

        satisfied = tuple(
            name for name in self._required_tools if name in completed
        )
        missing = tuple(
            name for name in self._required_tools if name not in attempted
        )
        failed = tuple(
            name
            for name in self._required_tools
            if name in attempted and name not in completed
        )

        verified = len(satisfied) == len(self._required_tools)

        if verified:
            message = "All required tools completed successfully."
        else:
            problems = []
            if missing:
                problems.append("not attempted: " + ", ".join(missing))
            if failed:
                problems.append("not completed successfully: " + ", ".join(failed))
            message = "Verification failed; " + "; ".join(problems) + "."

        return VerificationResult(
            verified=verified,
            required_tools=self._required_tools,
            completed_tools=satisfied,
            missing_tools=missing,
            failed_tools=failed,
            message=message,
        )
