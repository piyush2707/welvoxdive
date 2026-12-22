import json

import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_openai_provider_rejects_nonstandard_request_numbers(
    monkeypatch,
    value,
):
    provider = OpenAICompatibleProvider(
        "http://localhost:11434/v1",
        "test-model",
        extra_body={"temperature": value},
    )

    def unexpected_request(*args, **kwargs):
        pytest.fail("Invalid JSON request must not be sent")

    monkeypatch.setattr(
        "welvoxdive.providers.openai_compatible.build_provider_opener",
        unexpected_request,
    )

    with pytest.raises(ProviderError):
        provider._chat([
            {"role": "user", "content": "Hello"}
        ])


def test_openai_provider_accepts_standard_json_numbers(monkeypatch):
    provider = OpenAICompatibleProvider(
        "http://localhost:11434/v1",
        "test-model",
        extra_body={"temperature": 0.5},
    )

    captured = {}

    class FakeResponse:
        def read(self, size):
            return json.dumps({
                "choices": [{
                    "message": {
                        "content": '{"action":"answer","text":"OK"}'
                    }
                }]
            }).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class FakeOpener:
        def open(self, request, timeout):
            captured["body"] = request.data
            return FakeResponse()

    monkeypatch.setattr(
        "welvoxdive.providers.openai_compatible.build_provider_opener",
        lambda **kwargs: FakeOpener(),
    )

    result = provider._chat([
        {"role": "user", "content": "Hello"}
    ])

    assert result == '{"action":"answer","text":"OK"}'
    assert b"NaN" not in captured["body"]
    assert b"Infinity" not in captured["body"]
