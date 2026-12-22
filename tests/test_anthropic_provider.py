"""Tests for the native Anthropic Messages API provider."""

import io
import json
import urllib.error

import pytest

from welvoxdive.providers import FinalAnswer, ProviderError, ToolCall
from welvoxdive.providers.anthropic import AnthropicProvider


SECRET = "sk-ant-test-secret"


def anthropic_reply(text):
    return {
        "content": [
            {"type": "text", "text": text},
        ],
    }


class FakeResponse:
    def __init__(self, payload):
        if isinstance(payload, bytes):
            self.data = payload
        else:
            self.data = json.dumps(payload).encode("utf-8")

    def read(self, size=-1):
        if size is None or size < 0:
            return self.data
        return self.data[:size]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, open_function):
        self.open_function = open_function

    def open(self, request, timeout):
        return self.open_function(request, timeout)


def provider():
    return AnthropicProvider(
        model="claude-test",
        api_key=SECRET,
    )


def install_opener(monkeypatch, open_function):
    opener = FakeOpener(open_function)

    monkeypatch.setattr(
        "welvoxdive.providers.anthropic.build_provider_opener",
        lambda: opener,
    )

    return opener


def install_response(monkeypatch, payload, requests=None):
    if requests is None:
        requests = []

    def fake_open(request, timeout):
        requests.append((request, timeout))
        return FakeResponse(payload)

    install_opener(monkeypatch, fake_open)

    return requests


def test_final_answer_is_parsed(monkeypatch):
    install_response(
        monkeypatch,
        anthropic_reply(
            '{"action":"answer","text":"Task completed."}'
        ),
    )

    result = provider().next_step("Do the task", [], [])

    assert result == FinalAnswer("Task completed.")


def test_tool_call_is_parsed(monkeypatch):
    install_response(
        monkeypatch,
        anthropic_reply(
            '{"action":"tool","tool":"read_file",'
            '"params":{"path":"notes.txt"},"reason":"Read notes"}'
        ),
    )

    result = provider().next_step("Read my notes", [], [])

    assert result == ToolCall(
        "read_file",
        {"path": "notes.txt"},
        "Read notes",
    )


def test_request_uses_anthropic_messages_api(monkeypatch):
    requests = install_response(
        monkeypatch,
        anthropic_reply(
            '{"action":"answer","text":"Done."}'
        ),
    )

    instance = provider()
    instance.next_step("Finish task", [], [])

    request, timeout = requests[0]

    assert request.full_url == (
        "https://api.anthropic.com/v1/messages"
    )
    assert request.get_header("X-api-key") == SECRET
    assert request.get_header("Anthropic-version") == "2023-06-01"
    assert request.get_header("Content-type") == "application/json"
    assert timeout == 60.0

    body = json.loads(request.data)

    assert body["model"] == "claude-test"
    assert body["max_tokens"] == 1024
    assert body["system"]
    assert body["messages"][0]["content"] == "Task: Finish task"


def test_system_prompt_is_separate_from_conversation(monkeypatch):
    requests = install_response(
        monkeypatch,
        anthropic_reply(
            '{"action":"answer","text":"Done."}'
        ),
    )

    instance = provider()
    instance.next_step("Organize files", [], [])

    body = json.loads(requests[0][0].data)

    assert isinstance(body["system"], str)
    assert body["system"]
    assert all(
        message["role"] != "system"
        for message in body["messages"]
    )


def test_bad_format_is_retried_once(monkeypatch):
    requests = []

    responses = [
        anthropic_reply("This is not JSON."),
        anthropic_reply(
            '{"action":"answer","text":"Corrected."}'
        ),
    ]

    def fake_open(request, timeout):
        requests.append(json.loads(request.data))
        return FakeResponse(responses.pop(0))

    install_opener(monkeypatch, fake_open)

    result = provider().next_step("Do something", [], [])

    assert result == FinalAnswer("Corrected.")
    assert len(requests) == 2
    assert requests[1]["messages"][-1]["role"] == "user"
    assert "not a valid JSON object" in (
        requests[1]["messages"][-1]["content"]
    )


def test_format_retry_limit_can_be_disabled(monkeypatch):
    instance = AnthropicProvider(
        "claude-test",
        SECRET,
        format_retries=0,
    )

    requests = install_response(
        monkeypatch,
        anthropic_reply("Not JSON."),
    )

    with pytest.raises(ProviderError, match="expected format"):
        instance.next_step("Do something", [], [])

    assert len(requests) == 1


@pytest.mark.parametrize(
    "status,retryable",
    [
        (408, True),
        (429, True),
        (500, True),
        (503, True),
        (400, False),
        (401, False),
        (403, False),
    ],
)
def test_http_errors_have_correct_retryability(
    monkeypatch,
    status,
    retryable,
):
    def fake_open(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            status,
            "Test error",
            {},
            io.BytesIO(b'{"error":"test"}'),
        )

    install_opener(monkeypatch, fake_open)

    with pytest.raises(ProviderError) as info:
        provider().next_step("Do something", [], [])

    assert info.value.retryable is retryable
    assert str(status) in str(info.value)
    assert SECRET not in str(info.value)


def test_network_error_is_retryable(monkeypatch):
    def fake_open(request, timeout):
        raise urllib.error.URLError("connection failed")

    install_opener(monkeypatch, fake_open)

    with pytest.raises(ProviderError) as info:
        provider().next_step("Do something", [], [])

    assert info.value.retryable is True
    assert "Could not reach" in str(info.value)


@pytest.mark.parametrize(
    "payload",
    [
        b"not json",
        {"wrong": "shape"},
        {"content": "not a list"},
        {"content": []},
        {"content": [{"type": "image", "data": "abc"}]},
    ],
)
def test_invalid_responses_are_rejected(monkeypatch, payload):
    install_response(monkeypatch, payload)

    with pytest.raises(ProviderError):
        provider().next_step("Do something", [], [])


def test_empty_text_response_is_rejected(monkeypatch):
    install_response(
        monkeypatch,
        anthropic_reply("   "),
    )

    with pytest.raises(ProviderError, match="empty reply"):
        provider().next_step("Do something", [], [])


def test_multiple_text_blocks_are_joined(monkeypatch):
    install_response(
        monkeypatch,
        {
            "content": [
                {"type": "text", "text": '{"action":"answer",'},
                {"type": "text", "text": '"text":"Joined."}'},
            ]
        },
    )

    result = provider().next_step("Do something", [], [])

    assert result == FinalAnswer("Joined.")


def test_from_env_reads_api_key(monkeypatch):
    monkeypatch.setenv("MY_ANTHROPIC_KEY", SECRET)

    instance = AnthropicProvider.from_env(
        "claude-test",
        api_key_env="MY_ANTHROPIC_KEY",
    )

    assert instance._api_key == SECRET


def test_from_env_rejects_missing_key(monkeypatch):
    monkeypatch.delenv("MY_ANTHROPIC_KEY", raising=False)

    with pytest.raises(ProviderError, match="MY_ANTHROPIC_KEY"):
        AnthropicProvider.from_env(
            "claude-test",
            api_key_env="MY_ANTHROPIC_KEY",
        )


def test_repr_does_not_expose_api_key():
    instance = provider()

    assert SECRET not in repr(instance)
    assert "claude-test" in repr(instance)


def test_http_base_url_is_rejected():
    with pytest.raises(ValueError, match="HTTPS"):
        AnthropicProvider(
            "claude-test",
            SECRET,
            base_url="http://example.com/v1",
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"model": ""},
        {"api_key": ""},
        {"timeout": 0},
        {"max_tokens": 0},
        {"max_tokens": True},
        {"format_retries": -1},
        {"format_retries": 6},
    ],
)
def test_invalid_configuration_is_rejected(kwargs):
    values = {
        "model": "claude-test",
        "api_key": SECRET,
    }
    values.update(kwargs)

    with pytest.raises(ValueError):
        AnthropicProvider(**values)
