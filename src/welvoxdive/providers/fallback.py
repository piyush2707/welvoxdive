
"""Fallback routing across multiple AI providers."""

from __future__ import annotations

from typing import Sequence

from .base import Provider, ProviderError, Reply, StepRecord
from ..tools import ToolSpec


class FallbackProvider(Provider):
    """Try providers in order, falling back only on retryable errors."""

    name = "fallback"

    def __init__(self, providers: Sequence[Provider]) -> None:
        selected = tuple(providers)

        if len(selected) < 2:
            raise ValueError("At least two providers are required.")

        if any(not isinstance(provider, Provider) for provider in selected):
            raise TypeError("Every fallback entry must be a Provider.")

        self._providers = selected

    def __repr__(self) -> str:
        names = ", ".join(
            getattr(provider, "name", type(provider).__name__)
            for provider in self._providers
        )
        return f"FallbackProvider(providers=({names}))"

    def next_step(
        self,
        goal: str,
        tools: Sequence[ToolSpec],
        history: Sequence[StepRecord],
    ) -> Reply:
        """Return the first successful provider response."""

        last_error = None

        for provider in self._providers:
            try:
                return provider.next_step(goal, tools, history)

            except ProviderError as exc:
                if not exc.retryable:
                    raise

                last_error = exc

        if last_error is not None:
            raise last_error

        raise ProviderError("No provider could produce a response.")
