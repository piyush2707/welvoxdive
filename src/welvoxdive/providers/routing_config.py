
"""Configuration rules for task-based model routing."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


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

    def explain_route(self, goal: str) -> dict[str, Any]:
        """Explain which route matches a goal and why."""

        if not isinstance(goal, str):
            raise TypeError("Goal must be a string.")

        normalized_goal = goal.lower()

        matches = []

        for rule in self.rules:
            matched_keywords = tuple(
                keyword
                for keyword in rule.keywords
                if keyword in normalized_goal
            )

            if matched_keywords:
                matches.append((rule, matched_keywords))

        if not matches:
            return {
                "route": self.default_route,
                "matched_keywords": [],
                "priority": None,
                "used_default": True,
            }

        selected_rule, matched_keywords = max(
            matches,
            key=lambda item: item[0].priority,
        )

        return {
            "route": selected_rule.route,
            "matched_keywords": list(matched_keywords),
            "priority": selected_rule.priority,
            "used_default": False,
        }

    def select_route(self, goal: str) -> str:
        """Select the highest-priority matching route."""

        return self.explain_route(goal)["route"]

    def to_dict(self) -> dict[str, Any]:
        """Export the configuration as JSON-compatible data."""

        return {
            "default_route": self.default_route,
            "rules": [
                {
                    "route": rule.route,
                    "keywords": list(rule.keywords),
                    "priority": rule.priority,
                }
                for rule in self.rules
            ],
        }

    def to_json(self, *, indent: int = 2) -> str:
        """Serialize the configuration to a JSON string."""

        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, content: str) -> ModelRoutingConfig:
        """Load and validate a configuration from a JSON string."""

        if not isinstance(content, str):
            raise TypeError("JSON content must be a string.")

        data = json.loads(content)

        if not isinstance(data, Mapping):
            raise TypeError("JSON configuration must contain an object.")

        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ModelRoutingConfig:
        """Create a validated configuration from mapping data."""

        if not isinstance(data, Mapping):
            raise TypeError("Configuration data must be a mapping.")

        allowed_keys = {"default_route", "rules"}
        unknown_keys = set(data) - allowed_keys

        if unknown_keys:
            names = ", ".join(sorted(str(key) for key in unknown_keys))
            raise ValueError(f"Unknown configuration fields: {names}")

        if "default_route" not in data or "rules" not in data:
            raise ValueError(
                "Configuration requires default_route and rules."
            )

        raw_rules = data["rules"]

        if not isinstance(raw_rules, (list, tuple)):
            raise ValueError("Configuration rules must be a list or tuple.")

        rules = []

        for index, raw_rule in enumerate(raw_rules):
            if not isinstance(raw_rule, Mapping):
                raise TypeError(
                    f"Rule at index {index} must be a mapping."
                )

            allowed_rule_keys = {"route", "keywords", "priority"}
            unknown_rule_keys = set(raw_rule) - allowed_rule_keys

            if unknown_rule_keys:
                names = ", ".join(
                    sorted(str(key) for key in unknown_rule_keys)
                )
                raise ValueError(
                    f"Unknown fields in rule {index}: {names}"
                )

            if "route" not in raw_rule or "keywords" not in raw_rule:
                raise ValueError(
                    f"Rule at index {index} requires route and keywords."
                )

            keywords = raw_rule["keywords"]

            if not isinstance(keywords, (list, tuple)):
                raise ValueError(
                    f"Keywords in rule {index} must be a list or tuple."
                )

            rules.append(
                ModelRouteRule(
                    route=raw_rule["route"],
                    keywords=tuple(keywords),
                    priority=raw_rule.get("priority", 0),
                )
            )

        return cls(
            default_route=data["default_route"],
            rules=tuple(rules),
        )
