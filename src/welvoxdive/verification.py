"""Evidence-based task verification.

The independent verifier uses separately configured read-only inspection
functions. It does not assume that a tool's success message proves a change.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping, Protocol, Sequence

from .providers.base import StepOutcome, StepRecord


@dataclass(frozen=True)
class VerificationResult:
    verified: bool
    required_tools: tuple[str, ...]
    completed_tools: tuple[str, ...]
    missing_tools: tuple[str, ...]
    failed_tools: tuple[str, ...]
    message: str


class TaskVerifier(Protocol):
    def verify(
        self,
        goal: str,
        steps: Sequence[StepRecord],
    ) -> VerificationResult:
        ...


class RequiredToolsVerifier:
    """Check whether required tools completed successfully."""

    def __init__(self, required_tools: Sequence[str]) -> None:
        names = tuple(dict.fromkeys(name.strip() for name in required_tools))

        if not names:
            raise ValueError("At least one required tool must be specified.")
        if any(not name for name in names):
            raise ValueError("Required tool names cannot be empty.")

        self._required_tools = names

    def verify(self, goal: str, steps: Sequence[StepRecord]) -> VerificationResult:
        del goal
        completed = {
            step.call.tool for step in steps
            if step.outcome is StepOutcome.DONE
        }
        attempted = {step.call.tool for step in steps}

        satisfied = tuple(n for n in self._required_tools if n in completed)
        missing = tuple(n for n in self._required_tools if n not in attempted)
        failed = tuple(
            n for n in self._required_tools
            if n in attempted and n not in completed
        )
        return _result(self._required_tools, satisfied, missing, failed)


class ExpectedOutputVerifier:
    """Check for expected text in a tool's recorded output."""

    def __init__(self, expected_outputs: Mapping[str, str]) -> None:
        if not expected_outputs:
            raise ValueError("At least one expected tool output is required.")

        self._expected: dict[str, str] = {}
        for name, expected in expected_outputs.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Tool names cannot be empty.")
            if not isinstance(expected, str) or not expected.strip():
                raise ValueError("Expected output cannot be empty.")
            key = name.strip()
            if key in self._expected:
                raise ValueError(f"Duplicate tool name: {key}")
            self._expected[key] = expected.strip()

    def verify(self, goal: str, steps: Sequence[StepRecord]) -> VerificationResult:
        del goal
        required = tuple(self._expected)
        attempted = {s.call.tool for s in steps}
        matched = {
            s.call.tool for s in steps
            if s.outcome is StepOutcome.DONE
            and s.call.tool in self._expected
            and self._expected[s.call.tool] in s.output
        }
        satisfied = tuple(n for n in required if n in matched)
        missing = tuple(n for n in required if n not in attempted)
        failed = tuple(n for n in required if n in attempted and n not in matched)
        return _result(required, satisfied, missing, failed)


@dataclass(frozen=True)
class EvidenceCheck:
    """A read-only independent check for one tool.

    inspect must read current state independently. It must not perform
    the action being verified.
    """

    expected: str
    inspect: Callable[[], str]

    def __post_init__(self) -> None:
        if not isinstance(self.expected, str) or not self.expected.strip():
            raise ValueError("Evidence expectation cannot be empty.")
        if not callable(self.inspect):
            raise TypeError("inspect must be callable.")


class IndependentEvidenceVerifier:
    """Verify tool actions using separate read-only inspection functions.

    Each mapping key is a required tool name. The check's inspect function
    should read the resulting state from an independent source, such as
    reading a file back from disk.
    """

    def __init__(self, checks: Mapping[str, EvidenceCheck]) -> None:
        if not checks:
            raise ValueError("At least one independent evidence check is required.")

        self._checks: dict[str, EvidenceCheck] = {}
        for name, check in checks.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Tool names cannot be empty.")
            if not isinstance(check, EvidenceCheck):
                raise TypeError("Each check must be an EvidenceCheck.")
            key = name.strip()
            if key in self._checks:
                raise ValueError(f"Duplicate tool name: {key}")
            self._checks[key] = check

    def verify(self, goal: str, steps: Sequence[StepRecord]) -> VerificationResult:
        del goal

        required = tuple(self._checks)
        attempted = {step.call.tool for step in steps}
        successful = {
            step.call.tool for step in steps
            if step.outcome is StepOutcome.DONE
        }

        satisfied: list[str] = []
        missing: list[str] = []
        failed: list[str] = []

        for name, check in self._checks.items():
            if name not in attempted:
                missing.append(name)
                continue

            if name not in successful:
                failed.append(name)
                continue

            try:
                observed = check.inspect()
                matches = (
                    isinstance(observed, str)
                    and check.expected in observed
                )
            except Exception:
                matches = False

            if matches:
                satisfied.append(name)
            else:
                failed.append(name)

        return _result(
            required,
            tuple(satisfied),
            tuple(missing),
            tuple(failed),
        )


def _result(
    required: tuple[str, ...],
    satisfied: tuple[str, ...],
    missing: tuple[str, ...],
    failed: tuple[str, ...],
) -> VerificationResult:
    verified = len(satisfied) == len(required)

    if verified:
        message = "All required evidence checks passed."
    else:
        problems = []
        if missing:
            problems.append("not attempted: " + ", ".join(missing))
        if failed:
            problems.append("independent evidence did not match: " + ", ".join(failed))
        message = "Verification failed; " + "; ".join(problems) + "."

    return VerificationResult(
        verified=verified,
        required_tools=required,
        completed_tools=satisfied,
        missing_tools=missing,
        failed_tools=failed,
        message=message,
    )
