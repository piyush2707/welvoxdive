
"""Explicit task-based routing between multiple AI model providers."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..tools import ToolSpec
from .base import Provider, ProviderError, Reply, StepRecord
from .routing_config import ModelRoutingConfig


RouteSelector = Callable[
    [str, Sequence[ToolSpec], Sequence[StepRecord]],
    str,
]


class ModelRouter(Provider):
    """Select a provider using a selector or declarative configuration."""

    name = "model-router"

    def __init__(
        self,
        providers: Mapping[str, Provider],
        selector: RouteSelector | None = None,
        *,
        config: ModelRoutingConfig | None = None,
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

        if (selector is None) == (config is None):
            raise ValueError(
                "Provide exactly one of selector or config."
            )

        self._config = config

        if config is not None:
            if not isinstance(config, ModelRoutingConfig):
                raise TypeError("config must be a ModelRoutingConfig.")

            configured_routes = {
                config.default_route,
                *(rule.route for rule in config.rules),
            }

            unknown_routes = configured_routes - selected.keys()

            if unknown_routes:
                names = ", ".join(sorted(unknown_routes))
                raise ValueError(
                    f"Routing configuration references unknown routes: {names}"
                )

            self._selector = (
                lambda goal, tools, history: config.select_route(goal)
            )
        else:
            if not callable(selector):
                raise TypeError("selector must be callable.")

            self._selector = selector

        self._providers = selected

    def __repr__(self) -> str:
        routes = ", ".join(sorted(self._providers))
        return f"ModelRouter(routes=({routes}))"

    def explain_route(self, goal: str) -> dict[str, Any]:
        """Explain the selected route when using declarative configuration."""

        if self._config is None:
            raise ProviderError(
                "Route explanations require a ModelRoutingConfig."
            )

        return self._config.explain_route(goal)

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
