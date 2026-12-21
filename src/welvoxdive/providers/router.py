"""Explicit task-based routing between multiple AI model providers."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from ..tools import ToolSpec
from .base import Provider, ProviderError, Reply, StepRecord


RouteSelector = Callable[
    [str, Sequence[ToolSpec], Sequence[StepRecord]],
    str,
]


class ModelRouter(Provider):
    """Select a provider using an explicit task-routing function."""

    name = "model-router"

    def __init__(
        self,
        providers: Mapping[str, Provider],
        selector: RouteSelector,
    ) -> None:
        if not isinstance(providers, Mapping):
            raise TypeError("providers must be a mapping.")

        selected = {}

        for route, provider in providers.items():
            if not isinstance(route, str) or not route.strip():
                raise ValueError("Provider route names must be non-empty strings.")

            route = route.strip()

            if route in selected:
                raise ValueError(f"Duplicate provider route: {route}")

            if not isinstance(provider, Provider):
                raise TypeError(
                    f"Provider for route '{route}' must be a Provider."
                )

            selected[route] = provider

        if len(selected) < 2:
            raise ValueError("At least two provider routes are required.")

        if not callable(selector):
            raise TypeError("selector must be callable.")

        self._providers = selected
        self._selector = selector

    def __repr__(self) -> str:
        routes = ", ".join(sorted(self._providers))
        return f"ModelRouter(routes=({routes}))"

    def next_step(
        self,
        goal: str,
        tools: Sequence[ToolSpec],
        history: Sequence[StepRecord],
    ) -> Reply:
        """Select and call exactly one provider."""

        route = self._selector(goal, tools, history)

        if not isinstance(route, str) or not route.strip():
            raise ProviderError(
                "The model router returned an invalid provider route."
            )

        route = route.strip()
        provider = self._providers.get(route)

        if provider is None:
            raise ProviderError(
                f"The model router selected an unknown route: {route}"
            )

        return provider.next_step(goal, tools, history)
