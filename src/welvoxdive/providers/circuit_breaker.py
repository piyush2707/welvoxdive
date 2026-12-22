
"""Circuit breaker protection for unreliable AI providers."""

from __future__ import annotations

from collections.abc import Sequence

from ..tools import ToolSpec
from .base import Provider, ProviderError, Reply, StepRecord


class CircuitBreakerProvider(Provider):
    """Stop calling a provider after repeated retryable failures."""

    name = "circuit-breaker"

    def __init__(
        self,
        provider: Provider,
        *,
        failure_threshold: int = 3,
    ) -> None:
        if not isinstance(provider, Provider):
            raise TypeError("provider must be a Provider.")

        if (
            not isinstance(failure_threshold, int)
            or isinstance(failure_threshold, bool)
            or failure_threshold < 1
        ):
            raise ValueError(
                "failure_threshold must be a positive integer."
            )

        self._provider = provider
        self._failure_threshold = failure_threshold
        self._failure_count = 0
        self._is_open = False

    @property
    def failure_count(self) -> int:
        """Return the current consecutive retryable failure count."""

        return self._failure_count

    @property
    def is_open(self) -> bool:
        """Return whether provider calls are currently blocked."""

        return self._is_open

    @property
    def failure_threshold(self) -> int:
        """Return the configured failure threshold."""

        return self._failure_threshold

    def reset(self) -> None:
        """Manually close the circuit and clear failure history."""

        self._failure_count = 0
        self._is_open = False

    def next_step(
        self,
        goal: str,
        tools: Sequence[ToolSpec],
        history: Sequence[StepRecord],
    ) -> Reply:
        """Call the provider unless its circuit is open."""

        if self._is_open:
            raise ProviderError(
                "Provider circuit is open after repeated failures. "
                "Call reset() before trying again.",
                retryable=False,
            )

        try:
            reply = self._provider.next_step(
                goal,
                tools,
                history,
            )
        except ProviderError as exc:
            if exc.retryable:
                self._failure_count += 1

                if self._failure_count >= self._failure_threshold:
                    self._is_open = True

            raise
        else:
            self._failure_count = 0
            return reply
