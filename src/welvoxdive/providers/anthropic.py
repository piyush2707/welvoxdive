
"""Native provider for the Anthropic Messages API."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Optional, Sequence
from urllib.parse import urlparse

from ..tools import ToolSpec
from .base import (
    Provider,
    ProviderError,
    Reply,
    StepRecord,
)
from .openai_compatible import build_messages, parse_reply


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
        parsed = urlparse(base_url)

        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(
                "Anthropic API base_url must use HTTPS."
            )

        if not isinstance(model, str) or not model.strip():
            raise ValueError("A model name is required.")

        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("An Anthropic API key is required.")

        if timeout <= 0:
            raise ValueError("timeout must be positive.")

        if (
            not isinstance(max_tokens, int)
            or isinstance(max_tokens, bool)
            or max_tokens < 1
        ):
            raise ValueError("max_tokens must be a positive integer.")

        if (
            not isinstance(format_retries, int)
            or isinstance(format_retries, bool)
            or format_retries < 0
            or format_retries > 5
        ):
            raise ValueError(
                "format_retries must be an integer between 0 and 5."
            )

        self._url = base_url.rstrip("/") + "/messages"
        self._model = model.strip()
        self._api_key = api_key.strip()
        self._timeout = timeout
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
            raise ValueError("An API key environment variable name is required.")

        api_key = os.environ.get(api_key_env)

        if not api_key:
            raise ProviderError(
                f"Set the {api_key_env} environment variable to your API key."
            )

        return cls(
            model=model,
            api_key=api_key,
            **kwargs,
        )

    def __repr__(self) -> str:
        return (
            f"AnthropicProvider(model={self._model!r}, "
            f"url={self._url!r})"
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

    def _chat(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
    ) -> str:
        """Send one Messages API request and return its text response."""

        payload = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "system": system_prompt,
            "messages": messages,
        }

        request = urllib.request.Request(
            self._url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self._timeout,
            ) as response:
                raw = response.read()

        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode(
                "utf-8",
                errors="replace",
            )
            retryable = (
                exc.code in (408, 429)
                or 500 <= exc.code <= 599
            )

            raise ProviderError(
                f"The Anthropic service returned an error "
                f"(HTTP {exc.code}): {detail}",
                retryable=retryable,
            ) from None

        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)

            raise ProviderError(
                f"Could not reach the Anthropic service: {reason}",
                retryable=True,
            ) from None

        try:
            data = json.loads(raw)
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
