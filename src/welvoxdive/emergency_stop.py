
"""Global emergency-stop coordination for WelvoxDive."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .desktop_runtime import DesktopRuntime, RuntimeState
from .permissions import PermissionPolicy


@dataclass(frozen=True)
class EmergencyStopResult:
    """Report of components affected by an emergency stop."""

    stopped: bool
    runtime_stopped: bool
    components_stopped: tuple[str, ...]
    errors: tuple[str, ...]


class EmergencyStopController:
    """Stop the runtime and registered components through one control point."""

    def __init__(
        self,
        policy: PermissionPolicy,
        runtime: DesktopRuntime | None = None,
    ) -> None:
        if not isinstance(policy, PermissionPolicy):
            raise TypeError("policy must be a PermissionPolicy.")

        if runtime is not None and not isinstance(runtime, DesktopRuntime):
            raise TypeError("runtime must be a DesktopRuntime or None.")

        self._policy = policy
        self._runtime = runtime
        self._components: list[Any] = []

    @property
    def stopped(self) -> bool:
        return self._policy.stopped

    def register(self, component: Any) -> None:
        """Register a component exposing emergency_stop() or stop()."""
        if component is None:
            raise TypeError("component cannot be None.")

        if component is self._runtime or component is self._policy:
            raise ValueError("The runtime and policy are managed directly.")

        stop_method = getattr(component, "emergency_stop", None)
        ordinary_stop = getattr(component, "stop", None)

        if not callable(stop_method) and not callable(ordinary_stop):
            raise TypeError(
                "A component must provide emergency_stop() or stop()."
            )

        if component not in self._components:
            self._components.append(component)

    def unregister(self, component: Any) -> bool:
        """Remove a previously registered component."""
        if component not in self._components:
            return False

        self._components.remove(component)
        return True

    def emergency_stop(self) -> EmergencyStopResult:
        """Activate the global stop before notifying individual components."""
        self._policy.emergency_stop()

        runtime_stopped = False
        errors: list[str] = []
        stopped_names: list[str] = []

        if self._runtime is not None:
            try:
                self._runtime.stop()
                runtime_stopped = self._runtime.state is RuntimeState.STOPPED
            except Exception as exc:
                errors.append(
                    f"DesktopRuntime: {type(exc).__name__}: {exc}"
                )

        for component in tuple(self._components):
            stop_method = getattr(component, "emergency_stop", None)
            if not callable(stop_method):
                stop_method = getattr(component, "stop", None)

            try:
                stop_method()
                stopped_names.append(type(component).__name__)
            except Exception as exc:
                errors.append(
                    f"{type(component).__name__}: {type(exc).__name__}: {exc}"
                )

        return EmergencyStopResult(
            stopped=self._policy.stopped,
            runtime_stopped=runtime_stopped,
            components_stopped=tuple(stopped_names),
            errors=tuple(errors),
        )

    def resume(self) -> None:
        """Resume the policy, runtime, and components that support resuming.

        Components may expose resume() or reset(). Components without either
        method remain in their own stopped state and must be reinitialized
        separately by the host application.
        """
        self._policy.resume()

        try:
            if (
                self._runtime is not None
                and self._runtime.state is RuntimeState.STOPPED
            ):
                self._runtime.start()

            for component in tuple(self._components):
                resume_method = getattr(component, "resume", None)
                reset_method = getattr(component, "reset", None)

                if callable(resume_method):
                    resume_method()
                elif callable(reset_method):
                    reset_method()

        except Exception:
            # Fail closed if any part of recovery fails.
            self._policy.emergency_stop()

            if self._runtime is not None:
                self._runtime.stop()

            for component in tuple(self._components):
                stop_method = getattr(component, "emergency_stop", None)
                if not callable(stop_method):
                    stop_method = getattr(component, "stop", None)
                if callable(stop_method):
                    try:
                        stop_method()
                    except Exception:
                        pass

            raise
