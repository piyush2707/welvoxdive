
"""Validate WelvoxDive against a real Ollama model.

This performs genuine model inference without reading or modifying files.
"""

from __future__ import annotations

import os
import sys

from welvoxdive.providers import FinalAnswer, LocalModelProvider

MODEL = os.environ.get("WELVOXDIVE_LOCAL_MODEL", "qwen2.5:1.5b")
BASE_URL = os.environ.get(
    "WELVOXDIVE_LOCAL_BASE_URL",
    "http://127.0.0.1:11434/v1",
)
EXPECTED_MARKER = "WELVOXDIVE_LOCAL_OK"


def main() -> int:
    print("WelvoxDive real local-model validation")
    print("Provider: local (Ollama)")
    print(f"Model: {MODEL}")
    print(f"Endpoint: {BASE_URL}")

    provider = LocalModelProvider.ollama(
        MODEL,
        base_url=BASE_URL,
        timeout=180,
        format_retries=2,
    )

    reply = provider.next_step(
        (
            "This is a connectivity and inference test. "
            "Call the answer function with the exact text "
            f"{EXPECTED_MARKER}. Do not call any other function."
        ),
        [],
        [],
    )

    if not isinstance(reply, FinalAnswer):
        print(
            "FAIL: the model did not return a final answer. "
            f"Received: {type(reply).__name__}"
        )
        return 1

    if EXPECTED_MARKER not in reply.text:
        print("FAIL: expected marker was missing.")
        print(f"Model response: {reply.text}")
        return 1

    print("PASS: real local-model inference completed.")
    print(f"Model response: {reply.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
