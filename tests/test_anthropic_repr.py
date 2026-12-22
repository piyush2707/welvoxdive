
from welvoxdive.providers import AnthropicProvider


def test_anthropic_repr_hides_sensitive_url_path():
    provider = AnthropicProvider(
        model="test-model",
        api_key="test-api-key",
        base_url=(
            "https://api.example.com/"
            "private/tenant-secret/v1"
        ),
    )

    representation = repr(provider)

    assert "https://api.example.com" in representation
    assert "test-model" in representation
    assert "private" not in representation
    assert "tenant-secret" not in representation
    assert "messages" not in representation
    assert "test-api-key" not in representation
