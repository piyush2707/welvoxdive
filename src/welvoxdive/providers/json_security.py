"""Strict JSON parsing helpers for untrusted provider responses."""

from __future__ import annotations

import json
from typing import Any


MAX_JSON_NESTING_DEPTH = 64


def _reject_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    """Reject duplicate keys in every JSON object."""

    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key found")
        result[key] = value

    return result


def _reject_nonstandard_constant(value: str) -> Any:
    """Reject NaN and Infinity."""

    raise ValueError(f"non-standard JSON constant: {value}")


def _validate_nesting(text: str) -> None:
    """Reject excessively nested JSON before decoding."""

    depth = 0
    in_string = False
    escaped = False
    started = False

    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char in "[{":
            started = True
            depth += 1

            if depth > MAX_JSON_NESTING_DEPTH:
                raise ValueError(
                    "JSON nesting exceeds the maximum allowed depth"
                )

        elif char in "]}":
            if started:
                depth -= 1
                if depth < 0:
                    return
                if depth == 0:
                    started = False


def strict_json_loads(data: str | bytes) -> Any:
    """Decode JSON while rejecting duplicate keys, invalid constants and deep nesting."""

    if isinstance(data, bytes):
        text = data.decode("utf-8-sig")
    elif isinstance(data, str):
        text = data
    else:
        raise ValueError("JSON input must be text or bytes")

    _validate_nesting(text)

    try:
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
    except RecursionError:
        raise ValueError("JSON nesting is too deep") from None
