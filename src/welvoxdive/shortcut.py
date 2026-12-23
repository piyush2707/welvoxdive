
"""Global keyboard shortcut support for the WelvoxDive desktop popup."""

from __future__ import annotations

import re
from typing import Callable, Protocol


class ShortcutBackend(Protocol):
    """Interface implemented by global keyboard shortcut backends."""

    def start(self, shortcut: str, callback: Callable[[], None]) -> None:
        """Start listening for a global shortcut."""

    def stop(self) -> None:
        """Stop listening for the shortcut."""


class ShortcutConfig:
    """Validated configuration for a global keyboard shortcut."""

    _MODIFIERS = ("ctrl", "alt", "shift", "cmd")
    _KEY_PATTERN = re.compile(r"^[a-zA-Z0-9]+$")

    def __init__(self, combination: str = "<ctrl>+<alt>+space") -> None:
        self.combination = self._validate(combination)

    @classmethod
    def _validate(cls, combination: str) -> str:
        if not isinstance(combination, str):
            raise TypeError("Shortcut combination must be a string.")

        parts = combination.strip().lower().split("+")

        if len(parts) < 2:
            raise ValueError("A shortcut must contain a modifier and a key.")

        normalized: list[str] = []
        modifiers: set[str] = set()
        regular_keys: list[str] = []

        for part in parts:
            value = part.strip()

            if value.startswith("<") and value.endswith(">"):
                modifier = value[1:-1]

                if modifier not in cls._MODIFIERS:
                    raise ValueError("Unsupported shortcut modifier.")

                if modifier in modifiers:
                    raise ValueError("Shortcut modifiers cannot be repeated.")

                modifiers.add(modifier)
                normalized.append(f"<{modifier}>")
                continue

            if value == "space":
                regular_keys.append("space")
                normalized.append("space")
                continue

            if not cls._KEY_PATTERN.fullmatch(value):
                raise ValueError("Shortcut contains an invalid key.")

            regular_keys.append(value)
            normalized.append(value)

        if not modifiers:
            raise ValueError("A shortcut must include a modifier.")

        if len(regular_keys) != 1:
            raise ValueError("A shortcut must contain exactly one regular key.")

        return "+".join(normalized)


class PynputShortcutBackend:
    """Global shortcut backend powered by the optional pynput package."""

    def __init__(self) -> None:
        self._listener = None

    def start(self, shortcut: str, callback: Callable[[], None]) -> None:
        if self._listener is not None:
            raise RuntimeError("The shortcut listener is already running.")

        try:
            from pynput import keyboard
        except ImportError as exc:
            raise RuntimeError(
                "Global shortcuts require the optional 'pynput' package. "
                "Install WelvoxDive with its desktop dependencies."
            ) from exc

        listener = keyboard.GlobalHotKeys({shortcut: callback})
        listener.start()
        self._listener = listener

    def stop(self) -> None:
        listener = self._listener

        if listener is None:
            return

        self._listener = None
        listener.stop()
        listener.join(timeout=2.0)


class PopupShortcutController:
    """Manage the global shortcut that opens the WelvoxDive popup."""

    def __init__(
        self,
        on_trigger: Callable[[], None],
        config: ShortcutConfig | None = None,
        backend: ShortcutBackend | None = None,
    ) -> None:
        if not callable(on_trigger):
            raise TypeError("on_trigger must be callable.")

        if config is not None and not isinstance(config, ShortcutConfig):
            raise TypeError("config must be a ShortcutConfig.")

        if backend is not None:
            if not callable(getattr(backend, "start", None)):
                raise TypeError("backend must provide a start method.")
            if not callable(getattr(backend, "stop", None)):
                raise TypeError("backend must provide a stop method.")

        self._on_trigger = on_trigger
        self._config = config or ShortcutConfig()
        self._backend = backend or PynputShortcutBackend()
        self._running = False

    @property
    def combination(self) -> str:
        return self._config.combination

    @property
    def running(self) -> bool:
        return self._running

    def start(self) -> None:
        """Start listening for the configured global shortcut."""
        if self._running:
            return

        self._backend.start(
            self._config.combination,
            self._on_trigger,
        )
        self._running = True

    def stop(self) -> None:
        """Stop listening without affecting the desktop runtime."""
        if not self._running:
            return

        self._backend.stop()
        self._running = False
