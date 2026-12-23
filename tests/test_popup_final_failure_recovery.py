import pytest

from welvoxdive.desktop_popup import DesktopPopup
from welvoxdive.desktop_runtime import DesktopRuntime


class FailingClosePopup:
    def start(self):
        pass

    def show(self):
        pass

    def hide(self):
        pass

    def close(self):
        raise RuntimeError("Popup close failed.")


def test_runtime_closes_even_when_popup_close_fails():
    runtime = DesktopRuntime()
    desktop = DesktopPopup(
        runtime=runtime,
        popup=FailingClosePopup(),
    )

    desktop.start()

    with pytest.raises(RuntimeError, match="Popup close failed"):
        desktop.close()

    assert runtime.snapshot().state.value == "closed"
    assert desktop.started is False


def test_failed_popup_close_does_not_allow_restart():
    runtime = DesktopRuntime()
    desktop = DesktopPopup(
        runtime=runtime,
        popup=FailingClosePopup(),
    )

    desktop.start()

    with pytest.raises(RuntimeError):
        desktop.close()

    with pytest.raises(RuntimeError, match="cannot be restarted"):
        desktop.start()
