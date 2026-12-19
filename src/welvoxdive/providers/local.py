
"""Provider for local OpenAI-compatible model servers.

Compatible servers include Ollama, LM Studio, vLLM, LocalAI and
llama.cpp when they expose the /v1/chat/completions endpoint.

For safety, this provider only connects to loopback addresses.
It does not accept or transmit API keys.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse
from typing import Any, Optional

from .base import (
    ProviderError,
)
from .openai_compatible import OpenAICompatibleProvider


def _is_loopback_host(host: Optional[str]) -> bool:
    """Return True only for localhost or an IP loopback address."""
    if not host:
        return False

    if host.lower() == "localhost":
        return True

    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class LocalModelProvider(OpenAICompatibleProvider):
    """Connect to a local model server without using a cloud API key."""

    name = "local"

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        timeout: float = 60.0,
        format_retries: int = 1,
        extra_body: Optional[dict[str, Any]] = None,
    ) -> None:
        parsed = urlparse(base_url)

        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError(
                "Local model base_url must start with http:// or https://"
            )

        if not _is_loopback_host(parsed.hostname):
            raise ValueError(
                "LocalModelProvider only allows localhost or loopback IP addresses."
            )

        if not model.strip():
            raise ValueError("A model name is required.")

        super().__init__(
            base_url=base_url,
            model=model,
            api_key=None,
            timeout=timeout,
            format_retries=format_retries,
            extra_body=extra_body,
        )

    @classmethod
    def ollama(
        cls,
        model: str,
        *,
        base_url: str = "http://localhost:11434/v1",
        **kwargs: Any,
    ) -> "LocalModelProvider":
        """Create a provider for an Ollama OpenAI-compatible endpoint."""
        return cls(base_url=base_url, model=model, **kwargs)

    @classmethod
    def lm_studio(
        cls,
        model: str,
        *,
        base_url: str = "http://localhost:1234/v1",
        **kwargs: Any,
    ) -> "LocalModelProvider":
        """Create a provider for an LM Studio local server."""
        return cls(base_url=base_url, model=model, **kwargs)
