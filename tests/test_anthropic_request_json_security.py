
import json

import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_anthropic_provider_rejects_nonstandard_request_numbers(
    monkeypatch,
    value,
):
    provider = AnthropicProvider(
        model="test-model",
        api_key="test-api-key",
    )

    def unexpected_request(*args, **kwargs):
        pytest.fail("Invalid JSON request must not be sent")

    monkeypatch.setattr(
        "welvoxdive.providers.anthropic.build_provider_opener",
        unexpected_request,
    )

    with pytest.raises(ProviderError):
        provider._chat(
            "Test system prompt",
            [
                {
                    "role": "user",
                    "content": value,
                }
            ],
        )


def test_anthropic_provider_accepts_standard_json_numbers(monkeypatch):
    provider = AnthropicProvider(
        model="test-model",
        api_key="test-api-key",
    )

    captured = {}

    class FakeResponse:
        def read(self, size):
            return json.dumps({
                "content": [
                    {
                        "type": "text",
                        "text": '{"action":"answer","text":"OK"}',
                    }
                ]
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
        "welvoxdive.providers.anthropic.build_provider_opener",
        lambda: FakeOpener(),
    )

    result = provider._chat(
        "Test system prompt",
        [
            {
                "role": "user",
                "content": 0.5,
            }
        ],
    )

    assert result == '{"action":"answer","text":"OK"}'
    assert b"NaN" not in captured["body"]
    assert b"Infinity" not in captured["body"]
