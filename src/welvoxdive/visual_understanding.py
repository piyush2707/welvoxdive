"""Visual understanding interfaces for captured desktop frames."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from .screen_capture import ScreenFrame


@dataclass(frozen=True)
class VisualAnalysis:
    """Structured observations about a captured screen."""

    summary: str
    detected_text: tuple[str, ...] = ()
    visible_elements: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("Visual analysis needs a non-empty summary.")

        if not isinstance(self.detected_text, tuple):
            raise TypeError("detected_text must be a tuple.")

        if not isinstance(self.visible_elements, tuple):
            raise TypeError("visible_elements must be a tuple.")

        if not all(
            isinstance(item, str) and item.strip()
            for item in self.detected_text
        ):
            raise ValueError("Detected text entries must be non-empty strings.")

        if not all(
            isinstance(item, str) and item.strip()
            for item in self.visible_elements
        ):
            raise ValueError("Visible elements must be non-empty strings.")


class VisualUnderstandingAdapter(ABC):
    """Interface for AI or provider-based visual analysis."""

    def analyze(self, frame: ScreenFrame) -> VisualAnalysis:
        """Analyze a captured frame and validate the provider response."""

        if not isinstance(frame, ScreenFrame):
            raise TypeError("frame must be a ScreenFrame.")

        result = self._analyze(frame)

        if not isinstance(result, VisualAnalysis):
            raise TypeError(
                "Visual adapter must return a VisualAnalysis."
            )

        return result

    @abstractmethod
    def _analyze(self, frame: ScreenFrame) -> VisualAnalysis:
        """Implement visual analysis in a concrete provider."""
        raise NotImplementedError
