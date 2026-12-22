"""Security-hardened native provider for the Anthropic Messages API."""

from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.request
from typing import Sequence
from urllib.parse import urlparse

from ..tools import ToolSpec
from .base import Provider, ProviderError, Reply, StepRecord
from .http_security import build_provider_opener
from .json_security import strict_json_loads
from .openai_compatible import (
    _validate_request_nesting,
    build_messages,
    parse_reply,
)


MAX_RESPONSE_BYTES = 1_048_576
MAX_REQUEST_BYTES = 1_048_576
MAX_ERROR_DETAIL_BYTES = 300
MAX_FORMAT_RETRIES = 5


def _validate_timeout(timeout: object) -> float:
    """Validate a timeout without allowing huge integers to overflow."""

    if (
        not isinstance(timeout, (int, float))
        or isinstance(timeout, bool)
    ):
        raise ValueError("timeout must be a positive finite number.")

    try:
        timeout_value = float(timeout)
    except (OverflowError, ValueError):
        raise ValueError(
            "timeout must be a positive finite number."
        ) from None

    if not math.isfinite(timeout_value) or timeout_value <= 0:
        raise ValueError("timeout must be a positive finite number.")

    return timeout_value


class AnthropicProvider(Provider):
    """Connect to Claude models through Anthropic's Messages API."""

    name = "anthropic"

    def __init__(
        self,
        model: str,
        api_key: str,
        *,
        base_url: str = "https://api.anthropic.com/v1",
        timeout: float = 60.0,
        max_tokens: int = 1024,
        format_retries: int = 1,
    ) -> None:
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("A valid base_url is required.")

        if any(
            ord(char) <= 32 or ord(char) == 127
            for char in base_url
        ):
            raise ValueError(
                "base_url must not contain whitespace or control characters."
            )

        try:
            parsed = urlparse(base_url)
            hostname = parsed.hostname
            port = parsed.port
        except ValueError:
            raise ValueError(
                "Anthropic API base_url contains an invalid host or port."
            ) from None

        if (
            parsed.scheme != "https"
            or not hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError(
                "Anthropic API base_url must use HTTPS and must not "
                "contain embedded credentials, query parameters or fragments."
            )

        if port is not None and not 1 <= port <= 65535:
            raise ValueError(
                "Anthropic API base_url contains an invalid port."
            )

        if not isinstance(model, str) or not model.strip():
            raise ValueError("A model name is required.")

        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("An Anthropic API key is required.")

        if any(
            ord(char) <= 32 or ord(char) == 127
            for char in api_key
        ):
            raise ValueError(
                "The Anthropic API key must not contain whitespace "
                "or control characters."
            )

        timeout_value = _validate_timeout(timeout)

        if (
            not isinstance(max_tokens, int)
            or isinstance(max_tokens, bool)
            or max_tokens < 1
        ):
            raise ValueError(
                "max_tokens must be a positive integer."
            )

        if (
            not isinstance(format_retries, int)
            or isinstance(format_retries, bool)
            or not 0 <= format_retries <= MAX_FORMAT_RETRIES
        ):
            raise ValueError(
                f"format_retries must be between 0 and "
                f"{MAX_FORMAT_RETRIES}."
            )

        self._url = base_url.rstrip("/") + "/messages"
        self._safe_url = f"{parsed.scheme}://{parsed.netloc}"
        self._model = model.strip()
        self._api_key = api_key.strip()
        self._timeout = timeout_value
        self._max_tokens = max_tokens
        self._format_retries = format_retries

    @classmethod
    def from_env(
        cls,
        model: str,
        *,
        api_key_env: str = "ANTHROPIC_API_KEY",
        **kwargs,
    ) -> "AnthropicProvider":
        """Create a provider using an environment variable for the API key."""

        if not isinstance(api_key_env, str) or not api_key_env.strip():
            raise ValueError(
                "An API key environment variable name is required."
            )

        api_key = os.environ.get(api_key_env)

        if not api_key:
            raise ProviderError(
                f"Set the {api_key_env} environment variable "
                "to your API key."
            )

        return cls(
            model=model,
            api_key=api_key,
            **kwargs,
        )

    def __repr__(self) -> str:
        return (
            f"AnthropicProvider(model={self._model!r}, "
            f"url={self._safe_url!r})"
        )

    def next_step(
        self,
        goal: str,
        tools: Sequence[ToolSpec],
        history: Sequence[StepRecord],
    ) -> Reply:
        """Ask Claude for the next tool call or final answer."""

        messages = build_messages(goal, tools, history)
        system_prompt = messages[0]["content"]
        conversation = messages[1:]
        problem = "no reply"

        for _ in range(1 + self._format_retries):
            content = self._chat(system_prompt, conversation)

            try:
                return parse_reply(content)
            except ValueError as exc:
                problem = str(exc)
                conversation = conversation + [
                    {"role": "assistant", "content": content},
                    {
                        "role": "user",
                        "content": (
                            "Your last reply was not a valid JSON object "
                            "in the required format. Reply again with "
                            "only the JSON object."
                        ),
                    },
                ]

        raise ProviderError(
            "The Anthropic model did not reply in the expected format "
            f"({problem})."
        )

    def _redact(self, text: str) -> str:
        """Remove the configured API key from untrusted error text."""

        if self._api_key:
            return text.replace(self._api_key, "[REDACTED]")

        return text

    def _chat(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
    ) -> str:
        """Send one bounded Messages API request."""

        payload = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "system": system_prompt,
            "messages": messages,
        }

        try:
            _validate_request_nesting(payload)
            body = json.dumps(
                payload,
                allow_nan=False,
            ).encode("utf-8")
        except (
            ValueError,
            TypeError,
            OverflowError,
            RecursionError,
        ):
            raise ProviderError(
                "The Anthropic service request contains invalid JSON values."
            ) from None

        if len(body) > MAX_REQUEST_BYTES:
            raise ProviderError(
                "The Anthropic service request exceeded the "
                "maximum allowed size."
            )

        request = urllib.request.Request(
            self._url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )

        try:
            opener = build_provider_opener()

            with opener.open(
                request,
                timeout=self._timeout,
            ) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)

            if len(raw) > MAX_RESPONSE_BYTES:
                raise ProviderError(
                    "The Anthropic service response exceeded the "
                    "maximum allowed size."
                )

        except urllib.error.HTTPError as exc:
            detail = exc.read(
                MAX_ERROR_DETAIL_BYTES
            ).decode("utf-8", errors="replace")

            detail = self._redact(detail)

            retryable = (
                exc.code in (408, 429)
                or 500 <= exc.code <= 599
            )

            raise ProviderError(
                f"The Anthropic service returned an error "
                f"(HTTP {exc.code}): {detail}",
                retryable=retryable,
            ) from None

        except (urllib.error.URLError, TimeoutError, OSError):
            raise ProviderError(
                "Could not reach the AI service.",
                retryable=True,
            ) from None

        try:
            data = strict_json_loads(raw)
            blocks = data["content"]

            if not isinstance(blocks, list):
                raise TypeError

            text_blocks = [
                block["text"]
                for block in blocks
                if (
                    isinstance(block, dict)
                    and block.get("type") == "text"
                    and isinstance(block.get("text"), str)
                )
            ]

            content = "\n".join(text_blocks)

        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError(
                "The Anthropic service sent a reply in an unexpected format."
            ) from None

        if not content.strip():
            raise ProviderError(
                "The Anthropic service sent an empty reply."
            )

        return content
