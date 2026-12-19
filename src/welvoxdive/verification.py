"""Evidence-based task verification.

These verifiers inspect recorded tool outcomes and outputs. They do not
independently inspect external systems or prove that real-world state changed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Protocol, Sequence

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
        del goal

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

        return _result(self._required_tools, satisfied, missing, failed)


class ExpectedOutputVerifier:
    """Require each tool to return a specified piece of output.

    Matching is case-sensitive and checks for a substring. A matching output
    is evidence that the tool reported the expected result, not independent
    proof that an external action actually happened.
    """

    def __init__(self, expected_outputs: Mapping[str, str]) -> None:
        if not expected_outputs:
            raise ValueError("At least one expected tool output is required.")

        expectations: dict[str, str] = {}

        for raw_name, raw_expected in expected_outputs.items():
            if not isinstance(raw_name, str) or not raw_name.strip():
                raise ValueError("Tool names cannot be empty.")
            if not isinstance(raw_expected, str) or not raw_expected.strip():
                raise ValueError("Expected output cannot be empty.")

            name = raw_name.strip()
            if name in expectations:
                raise ValueError(f"Duplicate tool name: {name}")

            expectations[name] = raw_expected.strip()

        self._expected_outputs = expectations

    def verify(
        self,
        goal: str,
        steps: Sequence[StepRecord],
    ) -> VerificationResult:
        del goal

        required = tuple(self._expected_outputs)
        attempted = {step.call.tool for step in steps}
        matching: set[str] = set()

        for step in steps:
            expected = self._expected_outputs.get(step.call.tool)
            if expected is None or step.outcome is not StepOutcome.DONE:
                continue
            if expected in step.output:
                matching.add(step.call.tool)

        satisfied = tuple(name for name in required if name in matching)
        missing = tuple(name for name in required if name not in attempted)
        failed = tuple(
            name for name in required
            if name in attempted and name not in matching
        )

        return _result(required, satisfied, missing, failed)


def _result(
    required: tuple[str, ...],
    satisfied: tuple[str, ...],
    missing: tuple[str, ...],
    failed: tuple[str, ...],
) -> VerificationResult:
    verified = len(satisfied) == len(required)

    if verified:
        message = "All required tool evidence matched."
    else:
        problems = []
        if missing:
            problems.append("not attempted: " + ", ".join(missing))
        if failed:
            problems.append("evidence missing or unsuccessful: " + ", ".join(failed))
        message = "Verification failed; " + "; ".join(problems) + "."

    return VerificationResult(
        verified=verified,
        required_tools=required,
        completed_tools=satisfied,
        missing_tools=missing,
        failed_tools=failed,
        message=message,
    )
