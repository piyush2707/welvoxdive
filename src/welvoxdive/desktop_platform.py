"""Detect and describe the host desktop platform."""

from __future__ import annotations

import platform
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class DesktopPlatform(str, Enum):
    """Supported desktop operating-system families."""

    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class PlatformInfo:
    """A snapshot of the host operating-system information."""

    platform: DesktopPlatform
    system: str
    release: str
    version: str
    machine: str

    @property
    def is_supported(self) -> bool:
        """Return whether the OS has a planned desktop adapter."""
        return self.platform is not DesktopPlatform.UNKNOWN


def detect_platform(
    system: Optional[str] = None,
    release: Optional[str] = None,
    version: Optional[str] = None,
    machine: Optional[str] = None,
) -> PlatformInfo:
    """Detect the current OS, with optional values for testing."""

    actual_system = (
        platform.system() if system is None else system
    )
    actual_release = (
        platform.release() if release is None else release
    )
    actual_version = (
        platform.version() if version is None else version
    )
    actual_machine = (
        platform.machine() if machine is None else machine
    )

    normalized = actual_system.strip().lower()

    if normalized == "windows":
        family = DesktopPlatform.WINDOWS
    elif normalized in ("darwin", "mac", "macos"):
        family = DesktopPlatform.MACOS
    elif normalized == "linux":
        family = DesktopPlatform.LINUX
    else:
        family = DesktopPlatform.UNKNOWN

    return PlatformInfo(
        platform=family,
        system=actual_system,
        release=actual_release,
        version=actual_version,
        machine=actual_machine,
    )
