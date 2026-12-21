
"""Tests for the real-model demo entry point."""

import importlib.util
from pathlib import Path

from welvoxdive.providers import FinalAnswer, MockProvider


EXAMPLE_PATH = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "try_real_model.py"
)

SPEC = importlib.util.spec_from_file_location(
    "try_real_model_main",
    EXAMPLE_PATH,
)

if SPEC is None or SPEC.loader is None:
    raise ImportError("Could not load examples/try_real_model.py")

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_main_returns_zero_when_task_completes(monkeypatch, capsys):
    provider = MockProvider([
        FinalAnswer("Your notes contain groceries and project ideas.")
    ])

    monkeypatch.setattr(
        MODULE,
        "create_provider",
        lambda env: provider,
    )

    result = MODULE.main({
        "WELVOXDIVE_PROVIDER": "openai-compatible",
        "WELVOXDIVE_MODEL": "test-model",
    })

    output = capsys.readouterr().out

    assert result == 0
    assert "Result: completed" in output
    assert "Notes archived: none" in output
    assert "OK: the task finished" in output


def test_main_returns_one_when_provider_fails(monkeypatch, capsys):
    provider = MockProvider([])

    monkeypatch.setattr(
        MODULE,
        "create_provider",
        lambda env: provider,
    )

    result = MODULE.main({
        "WELVOXDIVE_PROVIDER": "openai-compatible",
        "WELVOXDIVE_MODEL": "test-model",
    })

    output = capsys.readouterr().out

    assert result == 1
    assert "Result: error" in output
    assert "The task did not finish" in output


def test_main_returns_three_when_setup_is_invalid(
    monkeypatch,
    capsys,
):
    def invalid_provider(env):
        raise ValueError("Test configuration error.")

    monkeypatch.setattr(
        MODULE,
        "create_provider",
        invalid_provider,
    )

    result = MODULE.main({
        "WELVOXDIVE_PROVIDER": "openai-compatible",
        "WELVOXDIVE_MODEL": "",
    })

    output = capsys.readouterr().out

    assert result == 3
    assert "Setup problem: Test configuration error." in output
