
"""The interface every AI provider implements.

The engine never talks to a specific vendor. It talks to a Provider, which
looks at the goal, the tools on offer and what has happened so far, and
answers with the next step: either a tool call or a final answer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Sequence, Union

from ..tools import ToolSpec


class ProviderError(Exception):
    """A provider could not produce a reply."""

    def __init__(
        self,
        message: str,
        *,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.retryable = retryable


@dataclass(frozen=True)
class ToolCall:
    """The provider wants a tool run.

    from_untrusted_content is True when the idea came from text found in a
    webpage, file or email rather than from the user. The permission layer
    always denies those.
    """

    tool: str
    params: dict[str, Any] = field(default_factory=dict)
    reason: str = ""
    from_untrusted_content: bool = False

    def __post_init__(self) -> None:
        if not self.tool.strip():
            raise ValueError("A tool call needs a tool name.")


@dataclass(frozen=True)
class FinalAnswer:
    """The provider is done and has a message for the user."""

    text: str


Reply = Union[ToolCall, FinalAnswer]


class StepOutcome(str, Enum):
    DONE = "done"
    DENIED = "denied"
    DECLINED = "declined"
    FAILED = "failed"
    STOPPED = "stopped"


@dataclass(frozen=True)
class StepRecord:
    """What happened when a tool call was tried. Fed back to the provider."""

    call: ToolCall
    outcome: StepOutcome
    output: str = ""


class Provider(ABC):
    """Base class for AI providers (cloud, local or mock)."""

    name: str = "provider"

    @abstractmethod
    def next_step(
        self,
        goal: str,
        tools: Sequence[ToolSpec],
        history: Sequence[StepRecord],
    ) -> Reply:
        """Return the next tool call, or a final answer."""
