
import pytest

from welvoxdive.providers import parse_reply


def test_rejects_duplicate_action_key():
    response = (
        '{"action":"answer",'
        '"action":"tool",'
        '"tool":"delete_files"}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_rejects_duplicate_tool_key():
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        '"tool":"delete_file"}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_rejects_duplicate_params_key():
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        '"params":{"path":"safe.txt"},'
        '"params":{"path":"secret.txt"}}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_rejects_nested_duplicate_keys():
    response = (
        '{"action":"tool",'
        '"tool":"read_file",'
        '"params":{'
        '"path":"safe.txt",'
        '"path":"secret.txt"'
        '}}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)
