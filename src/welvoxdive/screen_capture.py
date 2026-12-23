"""Permission-controlled desktop screen capture foundation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .actions import Action, ActionKind
from .desktop_runtime import DesktopRuntime, RuntimeState
from .permissions import Decision, PermissionPolicy, Verdict


@dataclass(frozen=True)
class ScreenFrame:
    """Immutable image data captured from a desktop screen."""

    data: bytes
    width: int
    height: int
    mime_type: str = "image/png"
    captured_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if not isinstance(self.data, bytes) or not self.data:
            raise ValueError("Screen image data must be non-empty bytes.")

        if (
            not isinstance(self.width, int)
            or isinstance(self.width, bool)
            or self.width <= 0
        ):
            raise ValueError("Screen width must be a positive integer.")

        if (
            not isinstance(self.height, int)
            or isinstance(self.height, bool)
            or self.height <= 0
        ):
            raise ValueError("Screen height must be a positive integer.")

        if self.mime_type not in {
            "image/png",
            "image/jpeg",
            "image/webp",
        }:
            raise ValueError("Unsupported screen image format.")


@dataclass(frozen=True)
class ScreenCaptureResult:
    """Result of a permission-checked capture request."""

    verdict: Verdict
    frame: ScreenFrame | None = None

    @property
    def captured(self) -> bool:
        return self.verdict.decision is Decision.ALLOW and self.frame is not None


class ScreenCaptureAdapter(ABC):
    """Base adapter for platform-specific screen capture implementations."""

    def __init__(
        self,
        runtime: DesktopRuntime,
        policy: PermissionPolicy,
    ) -> None:
        if not isinstance(runtime, DesktopRuntime):
            raise TypeError("runtime must be a DesktopRuntime.")

        if not isinstance(policy, PermissionPolicy):
            raise TypeError("policy must be a PermissionPolicy.")

        self._runtime = runtime
        self._policy = policy

    def capture(self) -> ScreenCaptureResult:
        """Capture only when runtime and permission policy allow it."""

        if self._runtime.state is not RuntimeState.RUNNING:
            raise RuntimeError("The desktop runtime must be running.")

        verdict = self._policy.check(
            Action(
                ActionKind.READ_SCREEN,
                "Capture the current desktop screen.",
            )
        )

        if verdict.decision is not Decision.ALLOW:
            return ScreenCaptureResult(verdict=verdict)

        frame = self._capture_screen()

        if not isinstance(frame, ScreenFrame):
            raise TypeError("Capture adapter must return a ScreenFrame.")

        return ScreenCaptureResult(
            verdict=verdict,
            frame=frame,
        )

    @abstractmethod
    def _capture_screen(self) -> ScreenFrame:
        """Implement actual capture in a platform-specific adapter."""
        raise NotImplementedError
