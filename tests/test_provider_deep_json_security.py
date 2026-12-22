import pytest

from welvoxdive.providers import parse_reply


@pytest.mark.parametrize(
    "nested_value",
    [
        "[" * 2000 + "0" + "]" * 2000,
        '{"level":' * 2000 + "0" + "}" * 2000,
    ],
)
def test_rejects_excessively_nested_json(nested_value):
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        f'"params":{{"value":{nested_value}}}'
        '}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)
