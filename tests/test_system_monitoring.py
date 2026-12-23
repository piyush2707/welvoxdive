import pytest

from welvoxdive.desktop_platform import DesktopPlatform, PlatformInfo
from welvoxdive.desktop_runtime import DesktopRuntime
from welvoxdive.permissions import Decision, PermissionLevel, PermissionPolicy
from welvoxdive.system_monitoring import (
    SystemMonitoringAdapter,
    SystemSnapshot,
)


def make_runtime():
    platform = PlatformInfo(
        platform=DesktopPlatform.LINUX,
        system="Linux",
        release="test",
        version="test",
        machine="test",
    )
    runtime = DesktopRuntime(platform)
    runtime.start()
    return runtime


class FakeSystemMonitor(SystemMonitoringAdapter):
    def __init__(self, runtime, policy, snapshot=None):
        super().__init__(runtime, policy)
        self.snapshot = snapshot or SystemSnapshot(
            cpu_percent=25.0,
            memory_percent=60.0,
            disk_percent=70.0,
            process_count=120,
        )
        self.read_count = 0

    def _read_system_snapshot(self):
        self.read_count += 1
        return self.snapshot


def test_trusted_policy_allows_read_only_system_snapshot():
    adapter = FakeSystemMonitor(
        make_runtime(),
        PermissionPolicy(PermissionLevel.TRUSTED),
    )

    result = adapter.read()

    assert result.verdict.decision is Decision.ALLOW
    assert result.collected
    assert result.snapshot.cpu_percent == 25.0
    assert result.snapshot.memory_percent == 60.0
    assert result.snapshot.disk_percent == 70.0
    assert result.snapshot.process_count == 120
    assert adapter.read_count == 1


def test_ask_first_policy_requests_approval_without_collecting():
    adapter = FakeSystemMonitor(
        make_runtime(),
        PermissionPolicy(PermissionLevel.ASK_FIRST),
    )

    result = adapter.read()

    assert result.verdict.decision is Decision.ASK
    assert not result.collected
    assert result.snapshot is None
    assert adapter.read_count == 0


def test_chat_only_policy_denies_system_monitoring():
    adapter = FakeSystemMonitor(
        make_runtime(),
        PermissionPolicy(PermissionLevel.CHAT_ONLY),
    )

    result = adapter.read()

    assert result.verdict.decision is Decision.DENY
    assert result.snapshot is None
    assert adapter.read_count == 0


def test_emergency_stop_prevents_system_collection():
    policy = PermissionPolicy(PermissionLevel.TRUSTED)
    adapter = FakeSystemMonitor(make_runtime(), policy)

    policy.emergency_stop()
    result = adapter.read()

    assert result.verdict.decision is Decision.DENY
    assert adapter.read_count == 0


def test_runtime_must_be_running():
    runtime = make_runtime()
    runtime.stop()

    adapter = FakeSystemMonitor(
        runtime,
        PermissionPolicy(PermissionLevel.TRUSTED),
    )

    with pytest.raises(RuntimeError):
        adapter.read()


@pytest.mark.parametrize(
    "field,value",
    [
        ("cpu_percent", -1),
        ("cpu_percent", 101),
        ("memory_percent", -0.1),
        ("memory_percent", 100.1),
        ("disk_percent", float("nan")),
        ("disk_percent", float("inf")),
        ("cpu_percent", True),
        ("memory_percent", "50"),
    ],
)
def test_invalid_resource_percentages_are_rejected(field, value):
    with pytest.raises(ValueError):
        SystemSnapshot(**{field: value})


@pytest.mark.parametrize("value", [-1, 1.5, True, "10"])
def test_invalid_process_count_is_rejected(value):
    with pytest.raises(ValueError):
        SystemSnapshot(process_count=value)


def test_snapshot_requires_timezone_aware_timestamp():
    from datetime import datetime

    with pytest.raises(ValueError):
        SystemSnapshot(captured_at=datetime(2026, 1, 1))


def test_adapter_rejects_invalid_snapshot_from_driver():
    class BrokenMonitor(SystemMonitoringAdapter):
        def _read_system_snapshot(self):
            return {"cpu": 20}

    adapter = BrokenMonitor(
        make_runtime(),
        PermissionPolicy(PermissionLevel.TRUSTED),
    )

    with pytest.raises(TypeError):
        adapter.read()


def test_adapter_requires_correct_dependencies():
    with pytest.raises(TypeError):
        FakeSystemMonitor(object(), PermissionPolicy())

    with pytest.raises(TypeError):
        FakeSystemMonitor(make_runtime(), object())


def test_adapter_is_abstract():
    with pytest.raises(TypeError):
        SystemMonitoringAdapter(
            make_runtime(),
            PermissionPolicy(PermissionLevel.TRUSTED),
        )
