
"""Tests for global emergency-stop coordination."""

import pytest

from welvoxdive.desktop_runtime import DesktopRuntime, RuntimeState
from welvoxdive.emergency_stop import EmergencyStopController
from welvoxdive.permissions import PermissionLevel, PermissionPolicy


class FakeComponent:
    def __init__(self):
        self.stopped = False
        self.resumed = False

    def emergency_stop(self):
        self.stopped = True

    def resume(self):
        self.stopped = False
        self.resumed = True


class StopOnlyComponent:
    def __init__(self):
        self.stopped = False

    def stop(self):
        self.stopped = True


class BrokenComponent:
    def __init__(self):
        self.stopped = False

    def emergency_stop(self):
        self.stopped = True

    def resume(self):
        raise RuntimeError("component resume failed")


class StopFailureComponent:
    def emergency_stop(self):
        raise RuntimeError("component stop failed")


def test_emergency_stop_stops_policy_runtime_and_components():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    runtime = DesktopRuntime()
    runtime.start()

    component = FakeComponent()
    controller = EmergencyStopController(policy, runtime)
    controller.register(component)

    result = controller.emergency_stop()

    assert result.stopped
    assert result.runtime_stopped
    assert policy.stopped
    assert runtime.state is RuntimeState.STOPPED
    assert component.stopped
    assert "FakeComponent" in result.components_stopped
    assert result.errors == ()


def test_emergency_stop_supports_components_with_stop_method():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    component = StopOnlyComponent()
    controller = EmergencyStopController(policy)
    controller.register(component)

    result = controller.emergency_stop()

    assert component.stopped
    assert result.components_stopped == ("StopOnlyComponent",)
    assert result.errors == ()


def test_resume_restores_policy_runtime_and_resumable_components():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    runtime = DesktopRuntime()
    runtime.start()

    component = FakeComponent()
    controller = EmergencyStopController(policy, runtime)
    controller.register(component)

    controller.emergency_stop()
    controller.resume()

    assert not policy.stopped
    assert runtime.state is RuntimeState.RUNNING
    assert not component.stopped
    assert component.resumed


def test_resume_fails_if_component_cannot_recover():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    runtime = DesktopRuntime()
    runtime.start()

    component = BrokenComponent()
    controller = EmergencyStopController(policy, runtime)
    controller.register(component)

    controller.emergency_stop()

    with pytest.raises(RuntimeError, match="component resume failed"):
        controller.resume()

    assert policy.stopped
    assert runtime.state is RuntimeState.STOPPED
    assert component.stopped


def test_stop_reports_component_errors_without_skipping_other_components():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    first = StopFailureComponent()
    second = FakeComponent()

    controller = EmergencyStopController(policy)
    controller.register(first)
    controller.register(second)

    result = controller.emergency_stop()

    assert result.stopped
    assert second.stopped
    assert "FakeComponent" in result.components_stopped
    assert len(result.errors) == 1
    assert "component stop failed" in result.errors[0]
    assert "StopFailureComponent" in result.errors[0]


def test_register_rejects_invalid_components():
    controller = EmergencyStopController(
        PermissionPolicy(PermissionLevel.TRUSTED)
    )

    with pytest.raises(TypeError):
        controller.register(None)

    with pytest.raises(TypeError):
        controller.register(object())


def test_runtime_and_policy_cannot_be_registered_as_components():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    runtime = DesktopRuntime()
    controller = EmergencyStopController(policy, runtime)

    with pytest.raises(ValueError):
        controller.register(policy)

    with pytest.raises(ValueError):
        controller.register(runtime)


def test_register_does_not_duplicate_component():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    component = FakeComponent()
    controller = EmergencyStopController(policy)

    controller.register(component)
    controller.register(component)

    result = controller.emergency_stop()

    assert result.components_stopped == ("FakeComponent",)


def test_unregister_removes_component():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    component = FakeComponent()
    controller = EmergencyStopController(policy)

    controller.register(component)

    assert controller.unregister(component)
    assert not controller.unregister(component)

    controller.emergency_stop()

    assert not component.stopped


def test_emergency_stop_is_idempotent():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = EmergencyStopController(policy)

    first = controller.emergency_stop()
    second = controller.emergency_stop()

    assert first.stopped
    assert second.stopped
    assert controller.stopped


def test_resume_clears_global_stop():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    controller = EmergencyStopController(policy)

    controller.emergency_stop()
    assert controller.stopped

    controller.resume()
    assert not controller.stopped
