
"""Tests for model routing configuration."""

import json

import pytest

from welvoxdive.providers.routing_config import (
    ModelRouteRule,
    ModelRoutingConfig,
)


def test_default_route_when_no_rule_matches():
    config = ModelRoutingConfig("fast", (ModelRouteRule("smart", ("complex",)),))
    assert config.select_route("Write a greeting") == "fast"


def test_matching_keyword_selects_route():
    config = ModelRoutingConfig("fast", (ModelRouteRule("smart", ("complex",)),))
    assert config.select_route("This is a complex task") == "smart"


def test_keyword_matching_is_case_insensitive():
    config = ModelRoutingConfig("fast", (ModelRouteRule("smart", ("RESEARCH",)),))
    assert config.select_route("Research this topic") == "smart"


def test_highest_priority_rule_wins():
    config = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("standard", ("code",), priority=1),
            ModelRouteRule("advanced", ("code",), priority=10),
        ),
    )
    assert config.select_route("Write code") == "advanced"


def test_first_rule_wins_when_priorities_are_equal():
    config = ModelRoutingConfig(
        "fast",
        (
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


@pytest.mark.parametrize(
    "keywords",
    [(), [], ("",), ("code", 123)],
)
def test_rule_rejects_invalid_keywords(keywords):
    with pytest.raises((ValueError, TypeError)):
        ModelRouteRule("smart", keywords)


@pytest.mark.parametrize("priority", [True, False, 1.5, "5", None])
def test_rule_rejects_invalid_priority(priority):
    with pytest.raises(ValueError):
        ModelRouteRule("smart", ("code",), priority=priority)


def test_config_rejects_invalid_default_route():
    with pytest.raises(ValueError):
        ModelRoutingConfig(" ", ())


def test_config_normalizes_default_route():
    config = ModelRoutingConfig(" fast ", ())
    assert config.default_route == "fast"


def test_config_rejects_non_tuple_rules():
    with pytest.raises(ValueError):
        ModelRoutingConfig("fast", [])


def test_config_rejects_invalid_rule_entries():
    with pytest.raises(TypeError):
        ModelRoutingConfig("fast", ("not a rule",))


@pytest.mark.parametrize("goal", [None, 123, [], {}])
def test_select_route_rejects_non_string_goal(goal):
    config = ModelRoutingConfig("fast", ())
    with pytest.raises(TypeError):
        config.select_route(goal)


def test_to_dict_exports_json_compatible_data():
    config = ModelRoutingConfig(
        "fast",
        (ModelRouteRule("smart", ("code", "research"), priority=5),),
    )

    assert config.to_dict() == {
        "default_route": "fast",
        "rules": [
            {
                "route": "smart",
                "keywords": ["code", "research"],
                "priority": 5,
            }
        ],
    }


def test_from_dict_creates_configuration():
    config = ModelRoutingConfig.from_dict({
        "default_route": "fast",
        "rules": [
            {
                "route": "smart",
                "keywords": ["code", "research"],
                "priority": 5,
            }
        ],
    })

    assert config.default_route == "fast"
    assert config.rules == (
        ModelRouteRule("smart", ("code", "research"), priority=5),
    )


def test_from_dict_defaults_missing_priority_to_zero():
    config = ModelRoutingConfig.from_dict({
        "default_route": "fast",
        "rules": [{"route": "smart", "keywords": ["code"]}],
    })

    assert config.rules[0].priority == 0


def test_from_dict_round_trip_preserves_configuration():
    original = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("smart", ("code",), priority=10),
            ModelRouteRule("balanced", ("research",), priority=5),
        ),
    )

    restored = ModelRoutingConfig.from_dict(original.to_dict())
    assert restored == original


def test_from_dict_rejects_non_mapping():
    with pytest.raises(TypeError):
        ModelRoutingConfig.from_dict("invalid")


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"default_route": "fast"},
        {"rules": []},
        {"default_route": "fast", "rules": [], "extra": True},
    ],
)
def test_from_dict_rejects_missing_or_unknown_fields(data):
    with pytest.raises(ValueError):
        ModelRoutingConfig.from_dict(data)


def test_from_dict_rejects_non_list_rules():
    with pytest.raises(ValueError):
        ModelRoutingConfig.from_dict({
            "default_route": "fast",
            "rules": "invalid",
        })


def test_from_dict_rejects_non_mapping_rule():
    with pytest.raises(TypeError):
        ModelRoutingConfig.from_dict({
            "default_route": "fast",
            "rules": ["invalid"],
        })


def test_from_dict_rejects_missing_rule_fields():
    with pytest.raises(ValueError):
        ModelRoutingConfig.from_dict({
            "default_route": "fast",
            "rules": [{"route": "smart"}],
        })


def test_from_dict_rejects_unknown_rule_fields():
    with pytest.raises(ValueError):
        ModelRoutingConfig.from_dict({
            "default_route": "fast",
            "rules": [{
                "route": "smart",
                "keywords": ["code"],
                "unknown": True,
            }],
        })


def test_from_dict_rejects_invalid_keywords_container():
    with pytest.raises(ValueError):
        ModelRoutingConfig.from_dict({
            "default_route": "fast",
            "rules": [{
                "route": "smart",
                "keywords": "code",
            }],
        })


@pytest.mark.parametrize("priority", [True, 1.5, "5", None])
def test_from_dict_rejects_invalid_priority(priority):
    with pytest.raises(ValueError):
        ModelRoutingConfig.from_dict({
            "default_route": "fast",
            "rules": [{
                "route": "smart",
                "keywords": ["code"],
                "priority": priority,
            }],
        })


def test_config_survives_json_serialization_round_trip():
    original = ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("advanced", ("research", "complex"), priority=10),
            ModelRouteRule("balanced", ("code",), priority=5),
        ),
    )

    restored = ModelRoutingConfig.from_dict(
        json.loads(json.dumps(original.to_dict()))
    )

    assert restored == original
    assert restored.select_route("Research a complex topic") == "advanced"


def test_json_round_trip_preserves_default_route():
    original = ModelRoutingConfig("fast", ())

    restored = ModelRoutingConfig.from_dict(
        json.loads(json.dumps(original.to_dict()))
    )

    assert restored.select_route("A simple task") == "fast"


def test_from_dict_accepts_tuple_rules():
    config = ModelRoutingConfig.from_dict({
        "default_route": "fast",
        "rules": (
            {"route": "smart", "keywords": ("code",)},
        ),
    })

    assert config.select_route("Write code") == "smart"
