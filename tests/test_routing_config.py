"""Tests for model routing configuration."""

import pytest

from welvoxdive.providers.routing_config import (
    ModelRouteRule,
    ModelRoutingConfig,
)


def test_default_route_when_no_rule_matches():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("smart", ("complex",)),
        ),
    )

    assert config.select_route("Write a short greeting") == "fast"


def test_matching_keyword_selects_route():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("smart", ("complex",)),
        ),
    )

    assert config.select_route("This is a complex task") == "smart"


def test_keyword_matching_is_case_insensitive():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("smart", ("RESEARCH",)),
        ),
    )

    assert config.select_route("Research this topic") == "smart"


def test_highest_priority_rule_wins():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("standard", ("code",), priority=1),
            ModelRouteRule("advanced", ("code",), priority=10),
        ),
    )

    assert config.select_route("Write code") == "advanced"


def test_first_rule_wins_when_priorities_are_equal():
    config = ModelRoutingConfig(
        default_route="fast",
        rules=(
            ModelRouteRule("first", ("code",), priority=5),
            ModelRouteRule("second", ("code",), priority=5),
        ),
    )

    assert config.select_route("Write code") == "first"


def test_rule_normalizes_route_and_keywords():
    rule = ModelRouteRule(" smart ", (" CODE ", " Research "))

    assert rule.route == "smart"
    assert rule.keywords == ("code", "research")


@pytest.mark.parametrize("route", ["", "   ", None, 123])
def test_rule_rejects_invalid_route(route):
    with pytest.raises(ValueError):
        ModelRouteRule(route, ("code",))


@pytest.mark.parametrize("keywords", [(), [], ("",), ("code", 123)])
def test_rule_rejects_invalid_keywords(keywords):
    with pytest.raises((ValueError, TypeError)):
        ModelRouteRule("smart", keywords)


def test_rule_rejects_boolean_priority():
    with pytest.raises(ValueError):
        ModelRouteRule("smart", ("code",), priority=True)


def test_config_rejects_invalid_default_route():
    with pytest.raises(ValueError):
        ModelRoutingConfig(" ", ())


def test_config_rejects_non_tuple_rules():
    with pytest.raises(ValueError):
        ModelRoutingConfig("fast", [])


def test_config_rejects_invalid_rule_entries():
    with pytest.raises(TypeError):
        ModelRoutingConfig("fast", ("not a rule",))


def test_select_route_rejects_non_string_goal():
    config = ModelRoutingConfig("fast", ())

    with pytest.raises(TypeError):
        config.select_route(None)
