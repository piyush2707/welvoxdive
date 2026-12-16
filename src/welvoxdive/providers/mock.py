"""A scripted provider for tests and demos. It calls no AI and needs no key."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from ..tools import ToolSpec
from .base import FinalAnswer, Provider, ProviderError, Reply, StepRecord, ToolCall


@dataclass(frozen=True)
class MockCall:
    """What the mock provider was asked, kept so tests can check it."""

    goal: str
    tool_names: tuple[str, ...]
    history: tuple[StepRecord, ...]


class MockProvider(Provider):
    """Replays a fixed list of replies, one per call, in order."""

    name = "mock"

    def __init__(self, script: Iterable[Reply]) -> None:
        self._script = list(script)
        for item in self._script:
            if not isinstance(item, (ToolCall, FinalAnswer)):
                raise TypeError("A script may only contain ToolCall and FinalAnswer items.")
        self._index = 0
        self.calls: list[MockCall] = []

    def next_step(
        self,
        goal: str,
        tools: Sequence[ToolSpec],
        history: Sequence[StepRecord],
    ) -> Reply:
        self.calls.append(MockCall(goal, tuple(t.name for t in tools), tuple(history)))
        if self._index >= len(self._script):
            raise ProviderError("The mock provider ran out of scripted replies.")
        reply = self._script[self._index]
        self._index += 1
        return reply
