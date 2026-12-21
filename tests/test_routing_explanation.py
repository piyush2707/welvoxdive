
"""Tests for explainable model routing decisions."""

import pytest

from welvoxdive.providers.routing_config import (
    ModelRouteRule,
    ModelRoutingConfig,
)


def test_explanation_reports_default_route():
    config = ModelRoutingConfig("fast", ())

    assert config.explain_route("simple greeting") == {
        "route": "fast",
        "matched_keywords": [],
        "priority": None,
        "used_default": True,
    }


def test_explanation_reports_matched_keywords():
    config = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule(
                "advanced",
                ("research", "complex", "analysis"),
                priority=5,
            ),
        ),
    )

    result = config.explain_route("Research this complex topic")

    assert result == {
        "route": "advanced",
        "matched_keywords": ["research", "complex"],
        "priority": 5,
        "used_default": False,
    }


def test_highest_priority_match_is_explained():
    config = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("standard", ("code",), priority=2),
            ModelRouteRule("advanced", ("code",), priority=10),
        ),
    )

    result = config.explain_route("Write code")

    assert result["route"] == "advanced"
    assert result["priority"] == 10
    assert result["matched_keywords"] == ["code"]
    assert result["used_default"] is False


def test_first_rule_wins_priority_tie():
    config = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("first", ("code",), priority=5),
            ModelRouteRule("second", ("code",), priority=5),
        ),
    )

    result = config.explain_route("Write code")

    assert result["route"] == "first"


def test_explanation_matching_is_case_insensitive():
    config = ModelRoutingConfig(
        "fast",
        (ModelRouteRule("advanced", ("research",), priority=3),),
    )

    result = config.explain_route("RESEARCH this topic")

    assert result["route"] == "advanced"
    assert result["matched_keywords"] == ["research"]


def test_select_route_matches_explanation():
    config = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("advanced", ("complex",), priority=8),
        ),
    )

    explanation = config.explain_route("A complex task")

    assert config.select_route("A complex task") == explanation["route"]


@pytest.mark.parametrize("goal", [None, 123, [], {}])
def test_explanation_rejects_non_string_goal(goal):
    config = ModelRoutingConfig("fast", ())

    with pytest.raises(TypeError):
        config.explain_route(goal)
