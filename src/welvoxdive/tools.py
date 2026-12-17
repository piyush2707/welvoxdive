"""Tools the agent can use.

A tool is a named ability, like "read a file". Each tool declares what kind of
action it performs (see actions.py). The agent engine builds an Action from
every tool call and sends it through the permission layer before the tool's
run function is ever called. Tool code must never be called any other way.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .actions import ActionKind

# Tools of these kinds bring outside content (file text, screen text) into the
# task, so their output counts as untrusted unless the tool says otherwise.
_UNTRUSTED_BY_DEFAULT = frozenset({ActionKind.READ_FILE, ActionKind.READ_SCREEN})

_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class ToolError(Exception):
    """A tool failed, or was used wrongly."""


class UnknownToolError(ToolError):
    """The named tool is not registered."""


@dataclass(frozen=True)
class ToolSpec:
    """What a model is allowed to know about a tool: its name, purpose and inputs.

    parameters is an optional JSON-schema-style description of the inputs.
    """

    name: str
    description: str
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    kind: ActionKind
    run: Callable[[dict[str, Any]], str]
    parameters: dict[str, Any] = field(default_factory=dict)
    returns_untrusted: Optional[bool] = None

    def __post_init__(self) -> None:
        if not _NAME.match(self.name):
            raise ValueError("Tool names use lowercase letters, digits and underscores.")
        if not self.description.strip():
            raise ValueError("A tool needs a description.")
        if not isinstance(self.kind, ActionKind):
            raise TypeError("kind must be an ActionKind")
        if self.kind is ActionKind.ANSWER:
            raise ValueError("Tools can't use the answer kind. Answers are not tools.")
        if not callable(self.run):
            raise TypeError("run must be callable")
        if self.returns_untrusted is not None and not isinstance(self.returns_untrusted, bool):
            raise TypeError("returns_untrusted must be True, False or None")

    @property
    def output_is_untrusted(self) -> bool:
        """True if this tool's output may contain text from outside the user.

        Defaults to True for tools that read files or the screen. A tool can
        set returns_untrusted explicitly, for example a browser tool.
        """
        if self.returns_untrusted is not None:
            return self.returns_untrusted
        return self.kind in _UNTRUSTED_BY_DEFAULT

    def spec(self) -> ToolSpec:
        return ToolSpec(self.name, self.description, dict(self.parameters))


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"A tool named '{tool.name}' is already registered.")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError:
            raise UnknownToolError(f"No tool named '{name}'.") from None

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def specs(self) -> tuple[ToolSpec, ...]:
        return tuple(self._tools[n].spec() for n in self.names())

    def __contains__(self, name: object) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

# end of tools.py
