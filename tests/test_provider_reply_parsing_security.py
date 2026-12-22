import pytest

from welvoxdive.providers import (
    FinalAnswer,
    parse_reply,
)


def test_rejects_multiple_json_actions():
    response = (
        '{"action":"answer","text":"Safe answer."} '
        '{"action":"tool","tool":"delete_files"}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_rejects_second_action_after_explanatory_text():
    response = (
        '{"action":"answer","text":"Safe answer."}\n'
        'Additional action: '
        '{"action":"tool","tool":"delete_files"}'
    )

    with pytest.raises(ValueError):
        parse_reply(response)


def test_still_accepts_one_json_action_with_chatter():
    response = (
        'Here is the answer:\n'
        '{"action":"answer","text":"Completed."}\n'
        'Hope that helps.'
    )

    assert parse_reply(response) == FinalAnswer("Completed.")
