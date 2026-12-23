
"""Trusted application definitions for the desktop runtime.

This module stores application launch specifications. It does not launch
or terminate processes. Execution belongs to a permission-checked adapter.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class AppSpec:
    """A trusted, explicitly registered desktop application."""

    app_id: str
    display_name: str
    executable: str
    arguments: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.app_id, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9._-]*", self.app_id
        ):
            raise ValueError("app_id must be a lowercase identifier.")

        if not isinstance(self.display_name, str) or not self.display_name.strip():
            raise ValueError("display_name must not be empty.")

        if not isinstance(self.executable, str) or not self.executable.strip():
            raise ValueError("executable must not be empty.")

        if "\x00" in self.executable:
            raise ValueError("executable cannot contain a null character.")

        if not isinstance(self.arguments, tuple):
            raise TypeError("arguments must be a tuple of strings.")

        if any(
            not isinstance(argument, str) or "\x00" in argument
            for argument in self.arguments
        ):
            raise ValueError("arguments must contain valid strings only.")

    @property
    def command(self) -> tuple[str, ...]:
        """Return an argument-safe command sequence for a future adapter."""
        return (self.executable, *self.arguments)


class ApplicationCatalog:
    """Allowlist of applications the desktop runtime may manage."""

    def __init__(self) -> None:
        self._applications: dict[str, AppSpec] = {}

    def register(self, application: AppSpec) -> None:
        """Register one trusted application definition."""
        if not isinstance(application, AppSpec):
            raise TypeError("application must be an AppSpec.")

        if application.app_id in self._applications:
            raise ValueError(
                f"Application already registered: {application.app_id}"
            )

        self._applications[application.app_id] = application

    def get(self, app_id: str) -> AppSpec:
        """Return a registered application or raise KeyError."""
        try:
            return self._applications[app_id]
        except KeyError:
            raise KeyError(f"Unknown application: {app_id}") from None

    def list_applications(self) -> tuple[AppSpec, ...]:
        """Return registered applications in stable ID order."""
        return tuple(
            self._applications[app_id]
            for app_id in sorted(self._applications)
        )

    def contains(self, app_id: str) -> bool:
        """Check whether an application ID is registered."""
        return app_id in self._applications
