"""Configuration rules for task-based model routing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class ModelRouteRule:
    """A keyword-based rule for selecting a model route."""

    route: str
    keywords: tuple[str, ...]
    priority: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.route, str) or not self.route.strip():
            raise ValueError("Route must be a non-empty string.")

        if not isinstance(self.keywords, tuple) or not self.keywords:
            raise ValueError("Keywords must be a non-empty tuple.")

        if not all(
            isinstance(word, str) and word.strip()
            for word in self.keywords
        ):
            raise ValueError("Every keyword must be a non-empty string.")

        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise ValueError("Priority must be an integer.")

        object.__setattr__(self, "route", self.route.strip())
        object.__setattr__(
            self,
            "keywords",
            tuple(word.strip().lower() for word in self.keywords),
        )


@dataclass(frozen=True)
class ModelRoutingConfig:
    """Validated configuration for task-based model selection."""

    default_route: str
    rules: tuple[ModelRouteRule, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.default_route, str) or not self.default_route.strip():
            raise ValueError("Default route must be a non-empty string.")

        if not isinstance(self.rules, tuple):
            raise ValueError("Rules must be a tuple.")

        if not all(isinstance(rule, ModelRouteRule) for rule in self.rules):
            raise TypeError("Every rule must be a ModelRouteRule.")

        object.__setattr__(self, "default_route", self.default_route.strip())

    def select_route(self, goal: str) -> str:
        """Select the highest-priority matching route."""

        if not isinstance(goal, str):
            raise TypeError("Goal must be a string.")

        normalized_goal = goal.lower()

        matches = [
            rule
            for rule in self.rules
            if any(keyword in normalized_goal for keyword in rule.keywords)
        ]

        if not matches:
            return self.default_route

        selected = max(matches, key=lambda rule: rule.priority)
        return selected.route
