import json

import pytest

from welvoxdive.action_log import ActionLog, ActionLogError


VALID_ENTRY = {
    "version": 1,
    "created_at": "2026-12-23T10:00:00+00:00",
    "state": "completed",
    "steps": [
        {
            "index": 1,
            "tool": "read_file",
            "outcome": "done",
        }
    ],
}


@pytest.mark.parametrize(
    "field,value",
    [
        ("version", True),
        ("version", 2),
        ("state", "unknown"),
        ("created_at", "not-a-date"),
        ("created_at", "2026-12-23T10:00:00"),
        ("steps", "not-a-list"),
    ],
)
def test_invalid_run_fields_are_rejected(tmp_path, field, value):
    entry = dict(VALID_ENTRY)
    entry[field] = value

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")

    with pytest.raises(ActionLogError):
        ActionLog(path).read()


@pytest.mark.parametrize(
    "field,value",
    [
        ("index", True),
        ("index", 2),
        ("tool", ""),
        ("tool", "   "),
        ("tool", "read\nfile"),
        ("outcome", "unknown"),
    ],
)
def test_invalid_step_fields_are_rejected(tmp_path, field, value):
    entry = json.loads(json.dumps(VALID_ENTRY))
    entry["steps"][0][field] = value

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")

    with pytest.raises(ActionLogError):
        ActionLog(path).read()


def test_unknown_entry_property_is_rejected(tmp_path):
    entry = dict(VALID_ENTRY)
    entry["unexpected"] = "value"

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")

    with pytest.raises(ActionLogError):
        ActionLog(path).read()


def test_missing_entry_property_is_rejected(tmp_path):
    entry = dict(VALID_ENTRY)
    del entry["state"]

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")

    with pytest.raises(ActionLogError):
        ActionLog(path).read()


def test_unknown_step_property_is_rejected(tmp_path):
    entry = json.loads(json.dumps(VALID_ENTRY))
    entry["steps"][0]["extra"] = "value"

    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(entry) + "\n", encoding="utf-8")

    with pytest.raises(ActionLogError):
        ActionLog(path).read()


def test_duplicate_json_property_is_rejected(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_text(
        '{"version":1,"version":1,'
        '"created_at":"2026-12-23T10:00:00+00:00",'
        '"state":"completed","steps":[]}\n',
        encoding="utf-8",
    )

    with pytest.raises(ActionLogError):
        ActionLog(path).read()


def test_valid_entry_is_still_readable(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_text(json.dumps(VALID_ENTRY) + "\n", encoding="utf-8")

    entries = ActionLog(path).read()

    assert len(entries) == 1
    assert entries[0].state == "completed"
    assert entries[0].steps[0].tool == "read_file"
