
from welvoxdive.providers import OpenAICompatibleProvider


def test_provider_repr_hides_sensitive_url_path():
    provider = OpenAICompatibleProvider(
        "https://api.example.com/private/tenant-secret/v1",
        "test-model",
        "test-api-key",
    )

    representation = repr(provider)

    assert "https://api.example.com" in representation
    assert "test-model" in representation
    assert "private" not in representation
    assert "tenant-secret" not in representation
    assert "chat/completions" not in representation
    assert "test-api-key" not in representation
