
"""Bounded retry decisions for temporary provider failures."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecoveryPolicy:
    """Decide whether a failed provider request may be retried."""

    max_provider_retries: int = 2

    def __post_init__(self) -> None:
        if (
            not isinstance(self.max_provider_retries, int)
            or isinstance(self.max_provider_retries, bool)
            or not 0 <= self.max_provider_retries <= 5
        ):
            raise ValueError(
                "max_provider_retries must be an integer between 0 and 5."
            )

    def should_retry(
        self,
        error: Exception,
        retries_used: int,
    ) -> bool:
        """Return True only for a bounded, explicitly retryable failure."""
        if not isinstance(error, Exception):
            raise TypeError("error must be an Exception.")

        if (
            not isinstance(retries_used, int)
            or isinstance(retries_used, bool)
            or retries_used < 0
        ):
            raise ValueError("retries_used must be a non-negative integer.")

        if retries_used >= self.max_provider_retries:
            return False

        if getattr(error, "retryable", False) is True:
            return True

        return isinstance(error, (ConnectionError, TimeoutError))
