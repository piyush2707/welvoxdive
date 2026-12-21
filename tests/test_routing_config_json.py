
"""Tests for JSON import and export of routing configuration."""

import json

import pytest

from welvoxdive.providers.routing_config import (
    ModelRouteRule,
    ModelRoutingConfig,
)


def make_config():
    return ModelRoutingConfig(
        "fast",
        (
            ModelRouteRule("advanced", ("research", "complex"), priority=10),
            ModelRouteRule("balanced", ("code",), priority=5),
        ),
    )


def test_to_json_returns_valid_json_string():
    config = make_config()

    content = config.to_json()
    data = json.loads(content)

    assert isinstance(content, str)
    assert data["default_route"] == "fast"
    assert len(data["rules"]) == 2


def test_from_json_restores_configuration():
    original = make_config()

    restored = ModelRoutingConfig.from_json(original.to_json())

    assert restored == original


def test_json_round_trip_preserves_route_selection():
    original = make_config()

    restored = ModelRoutingConfig.from_json(original.to_json())

    assert restored.select_route("Research a complex topic") == "advanced"
    assert restored.select_route("Write code") == "balanced"
    assert restored.select_route("Write a greeting") == "fast"


def test_to_json_supports_custom_indentation():
    content = make_config().to_json(indent=4)

    assert "\n    " in content
    assert ModelRoutingConfig.from_json(content) == make_config()


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{invalid json}",
        '{"default_route": ',
        "not json",
    ],
)
def test_from_json_rejects_invalid_json(content):
    with pytest.raises(json.JSONDecodeError):
        ModelRoutingConfig.from_json(content)


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        '"fast"',
        "123",
        "null",
        "true",
    ],
)
def test_from_json_rejects_non_object_json(content):
    with pytest.raises(TypeError, match="must contain an object"):
        ModelRoutingConfig.from_json(content)


def test_from_json_rejects_non_string_input():
    with pytest.raises(TypeError, match="must be a string"):
        ModelRoutingConfig.from_json(None)


def test_from_json_rejects_invalid_configuration():
    content = json.dumps({
        "default_route": "fast",
        "rules": [
            {
                "route": "advanced",
                "keywords": [],
                "priority": 10,
            }
        ],
    })

    with pytest.raises(ValueError):
        ModelRoutingConfig.from_json(content)


def test_from_json_rejects_unknown_fields():
    content = json.dumps({
        "default_route": "fast",
        "rules": [],
        "unexpected": True,
    })

    with pytest.raises(ValueError, match="Unknown configuration fields"):
        ModelRoutingConfig.from_json(content)


def test_from_json_defaults_missing_priority():
    content = json.dumps({
        "default_route": "fast",
        "rules": [
            {
                "route": "advanced",
                "keywords": ["research"],
            }
        ],
    })

    config = ModelRoutingConfig.from_json(content)

    assert config.rules[0].priority == 0


def test_from_json_rejects_boolean_priority():
    content = json.dumps({
        "default_route": "fast",
        "rules": [
            {
                "route": "advanced",
                "keywords": ["research"],
                "priority": True,
            }
        ],
    })

    with pytest.raises(ValueError, match="Priority must be an integer"):
        ModelRoutingConfig.from_json(content)
