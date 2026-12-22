
import pytest

from welvoxdive.providers import parse_reply


@pytest.mark.parametrize(
    "value",
    ["NaN", "Infinity", "-Infinity"],
)
def test_rejects_nonstandard_numeric_constants(value):
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        f'"params":{{"value":{value}}}'
        '}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_rejects_nonstandard_constant_in_nested_params():
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        '"params":{"options":{"limit":Infinity}}}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_still_accepts_valid_json_numbers():
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        '"params":{"integer":10,"decimal":2.5}}'
    )

    result = parse_reply(response)

    assert result.params == {
        "integer": 10,
        "decimal": 2.5,
    }
