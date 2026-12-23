
import sys
from types import SimpleNamespace

import pytest

from welvoxdive.shortcut import (
    PopupShortcutController,
    PynputShortcutBackend,
    ShortcutConfig,
)


class FakeBackend:
    def __init__(self):
        self.shortcut = None
        self.callback = None
        self.start_count = 0
        self.stop_count = 0

    def start(self, shortcut, callback):
        self.shortcut = shortcut
        self.callback = callback
        self.start_count += 1

    def stop(self):
        self.stop_count += 1


def test_default_shortcut_configuration():
    config = ShortcutConfig()

    assert config.combination == "<ctrl>+<alt>+space"


def test_custom_shortcut_configuration():
    config = ShortcutConfig("<shift>+<cmd>+w")

    assert config.combination == "<shift>+<cmd>+w"


@pytest.mark.parametrize(
    "combination",
    [
        "",
        "space",
        "<ctrl>",
        "ctrl+space",
        "<unknown>+space",
        "<ctrl>+<ctrl>+space",
        "<ctrl>+<alt>+space+enter",
        "<ctrl>+<alt>+bad key",
        "<ctrl>+<alt>+",
    ],
)
def test_invalid_shortcuts_are_rejected(combination):
    with pytest.raises(ValueError):
        ShortcutConfig(combination)


def test_non_string_shortcut_is_rejected():
    with pytest.raises(TypeError):
        ShortcutConfig(None)


def test_controller_requires_callable_callback():
    with pytest.raises(TypeError):
        PopupShortcutController("not callable")


def test_controller_validates_config():
    with pytest.raises(TypeError):
        PopupShortcutController(lambda: None, config="invalid")


def test_controller_validates_backend():
    with pytest.raises(TypeError):
        PopupShortcutController(
            lambda: None,
            backend=object(),
        )


def test_controller_uses_default_shortcut():
    controller = PopupShortcutController(lambda: None)

    assert controller.combination == "<ctrl>+<alt>+space"
    assert controller.running is False


def test_start_registers_global_shortcut():
    backend = FakeBackend()
    controller = PopupShortcutController(
        lambda: None,
        backend=backend,
    )

    controller.start()

    assert controller.running is True
    assert backend.shortcut == "<ctrl>+<alt>+space"
    assert backend.start_count == 1


def test_shortcut_callback_triggers_popup():
    backend = FakeBackend()
    triggered = []

    controller = PopupShortcutController(
        lambda: triggered.append("opened"),
        backend=backend,
    )

    controller.start()
    backend.callback()

    assert triggered == ["opened"]


def test_start_is_idempotent():
    backend = FakeBackend()
    controller = PopupShortcutController(
        lambda: None,
        backend=backend,
    )

    controller.start()
    controller.start()

    assert backend.start_count == 1


def test_stop_unregisters_shortcut():
    backend = FakeBackend()
    controller = PopupShortcutController(
        lambda: None,
        backend=backend,
    )

    controller.start()
    controller.stop()

    assert controller.running is False
    assert backend.stop_count == 1


def test_stop_is_idempotent():
    backend = FakeBackend()
    controller = PopupShortcutController(
        lambda: None,
        backend=backend,
    )

    controller.stop()

    assert backend.stop_count == 0


def test_controller_can_restart_after_stop():
    backend = FakeBackend()
    controller = PopupShortcutController(
        lambda: None,
        backend=backend,
    )

    controller.start()
    controller.stop()
    controller.start()

    assert controller.running is True
    assert backend.start_count == 2


def test_failed_start_does_not_mark_controller_running():
    class FailingBackend:
        def start(self, shortcut, callback):
            raise RuntimeError("Listener unavailable.")

        def stop(self):
            pass

    controller = PopupShortcutController(
        lambda: None,
        backend=FailingBackend(),
    )

    with pytest.raises(RuntimeError):
        controller.start()

    assert controller.running is False


def test_pynput_backend_requires_optional_dependency(monkeypatch):
    monkeypatch.setitem(sys.modules, "pynput", None)

    backend = PynputShortcutBackend()

    with pytest.raises(RuntimeError, match="pynput"):
        backend.start("<ctrl>+<alt>+space", lambda: None)


def test_pynput_backend_starts_and_stops_listener(monkeypatch):
    class FakeListener:
        def __init__(self, hotkeys):
            self.hotkeys = hotkeys
            self.started = False
            self.stopped = False
            self.joined = False

        def start(self):
            self.started = True

        def stop(self):
            self.stopped = True

        def join(self, timeout=None):
            self.joined = True

    listener_holder = {}

    def make_listener(hotkeys):
        listener = FakeListener(hotkeys)
        listener_holder["listener"] = listener
        return listener

    fake_keyboard = SimpleNamespace(GlobalHotKeys=make_listener)
    fake_pynput = SimpleNamespace(keyboard=fake_keyboard)

    monkeypatch.setitem(sys.modules, "pynput", fake_pynput)

    backend = PynputShortcutBackend()
    callback = lambda: None

    backend.start("<ctrl>+<alt>+space", callback)

    listener = listener_holder["listener"]

    assert listener.started is True
    assert listener.hotkeys["<ctrl>+<alt>+space"] is callback

    backend.stop()

    assert listener.stopped is True
    assert listener.joined is True


def test_pynput_backend_stop_is_safe_without_listener():
    backend = PynputShortcutBackend()

    backend.stop()
