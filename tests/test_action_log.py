
import json

import pytest

from welvoxdive.action_log import (
    ActionLog,
    ActionLogError,
    LoggedRun,
)
from welvoxdive.engine import Event, RunResult, RunState
from welvoxdive.providers import StepOutcome, StepRecord, ToolCall


def make_result(
    *,
    goal="private task text",
    output="private tool output",
    params=None,
):
    call = ToolCall(
        "read_file",
        params if params is not None else {"path": "secret.txt"},
        reason="Read a private file",
    )
    step = StepRecord(call, StepOutcome.DONE, output)

    return RunResult(
        goal=goal,
        state=RunState.COMPLETED,
        message="private final answer",
        steps=(step,),
        events=(Event(RunState.COMPLETED, "private event"),),
    )


def test_missing_log_reads_as_empty(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    assert log.read() == ()
    assert "(no saved runs)" in log.render()


def test_append_and_read_run(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    saved = log.append(make_result())
    entries = log.read()

    assert len(entries) == 1
    assert isinstance(saved, LoggedRun)
    assert entries[0].state == "completed"
    assert entries[0].steps[0].tool == "read_file"
    assert entries[0].steps[0].outcome == "done"


def test_append_creates_parent_directories(tmp_path):
    log = ActionLog(tmp_path / "nested" / "logs" / "history.jsonl")

    log.append(make_result())

    assert log.path.is_file()
    assert len(log.read()) == 1


def test_multiple_runs_are_saved_in_order(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    log.append(make_result(goal="first"))
    log.append(make_result(goal="second"))

    assert len(log.read()) == 2


def test_read_limit_returns_newest_runs(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    for _ in range(3):
        log.append(make_result())

    assert len(log.read(limit=2)) == 2


@pytest.mark.parametrize("limit", [0, -1, 1001, True, 1.5, "2"])
def test_invalid_read_limit_is_rejected(tmp_path, limit):
    log = ActionLog(tmp_path / "history.jsonl")

    with pytest.raises(ValueError):
        log.read(limit=limit)


def test_render_includes_run_and_step_details(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")
    log.append(make_result())

    report = log.render()

    assert "WelvoxDive Action History" in report
    assert "State: completed" in report
    assert "read_file -> done" in report


def test_sensitive_task_content_is_not_saved(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    log.append(make_result())

    saved_text = log.path.read_text(encoding="utf-8")

    assert "private task text" not in saved_text
    assert "private tool output" not in saved_text
    assert "private final answer" not in saved_text
    assert "private event" not in saved_text
    assert "secret.txt" not in saved_text
    assert "Read a private file" not in saved_text


def test_tool_name_and_outcome_are_saved(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    log.append(make_result())

    saved_text = log.path.read_text(encoding="utf-8")

    assert "read_file" in saved_text
    assert "done" in saved_text


def test_empty_run_can_be_saved(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")
    result = RunResult(
        goal="hello",
        state=RunState.COMPLETED,
        message="Hello",
        steps=(),
        events=(),
    )

    log.append(result)

    assert log.read()[0].steps == ()


def test_non_result_input_is_rejected(tmp_path):
    log = ActionLog(tmp_path / "history.jsonl")

    with pytest.raises(TypeError):
        log.append("not a result")


def test_corrupt_json_is_reported(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_text("{invalid json}\n", encoding="utf-8")

    with pytest.raises(ActionLogError, match="line 1"):
        ActionLog(path).read()


def test_unsupported_entry_version_is_reported(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_text(
        json.dumps({"version": 99}) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ActionLogError, match="line 1"):
        ActionLog(path).read()


def test_invalid_utf8_is_reported(tmp_path):
    path = tmp_path / "history.jsonl"
    path.write_bytes(b"\xff\xfe")

    with pytest.raises(ActionLogError, match="UTF-8"):
        ActionLog(path).read()


def test_directory_cannot_be_used_as_log_file(tmp_path):
    path = tmp_path / "history"
    path.mkdir()

    with pytest.raises(ActionLogError, match="regular file"):
        ActionLog(path).read()


def test_symbolic_link_log_is_rejected(tmp_path):
    target = tmp_path / "target.jsonl"
    target.write_text("", encoding="utf-8")

    link = tmp_path / "linked.jsonl"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symbolic links are unavailable on this platform.")

    with pytest.raises(ActionLogError, match="Symbolic link"):
        ActionLog(link).read()


def test_log_size_limit_is_enforced(tmp_path, monkeypatch):
    import welvoxdive.action_log as action_log_module

    path = tmp_path / "history.jsonl"
    path.write_text("x" * 20, encoding="utf-8")

    monkeypatch.setattr(action_log_module, "MAX_LOG_BYTES", 10)

    with pytest.raises(ActionLogError, match="size limit"):
        ActionLog(path).read()


def test_append_respects_entry_limit(tmp_path, monkeypatch):
    import welvoxdive.action_log as action_log_module

    log = ActionLog(tmp_path / "history.jsonl")
    log.append(make_result())

    monkeypatch.setattr(action_log_module, "MAX_LOG_ENTRIES", 1)

    with pytest.raises(ActionLogError, match="entry limit"):
        log.append(make_result())


def test_append_rejects_oversized_new_entry(tmp_path, monkeypatch):
    import welvoxdive.action_log as action_log_module

    monkeypatch.setattr(action_log_module, "MAX_LOG_BYTES", 1)

    log = ActionLog(tmp_path / "history.jsonl")

    with pytest.raises(ActionLogError, match="size limit"):
        log.append(make_result())
