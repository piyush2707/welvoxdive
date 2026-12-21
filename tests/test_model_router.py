
"""Tests for explicit multi-model routing."""

import pytest

from welvoxdive.providers import FinalAnswer, Provider, ProviderError
from welvoxdive.providers.router import ModelRouter


class FakeProvider(Provider):
    def __init__(self, reply=None):
        self.reply = reply
        self.calls = 0

    def next_step(self, goal, tools, history):
        self.calls += 1
        return self.reply


def make_router(providers=None, selector=None):
    if providers is None:
        providers = {
            "primary": FakeProvider(FinalAnswer("Primary")),
            "backup": FakeProvider(FinalAnswer("Backup")),
        }

    if selector is None:
        selector = lambda goal, tools, history: "primary"

    return ModelRouter(providers, selector=selector)


def test_router_selects_requested_provider():
    fast = FakeProvider(FinalAnswer("Fast response"))
    smart = FakeProvider(FinalAnswer("Smart response"))

    router = ModelRouter(
        {"fast": fast, "smart": smart},
        selector=lambda goal, tools, history: "smart",
    )

    result = router.next_step("Test task", [], [])

    assert result == FinalAnswer("Smart response")
    assert fast.calls == 0
    assert smart.calls == 1


def test_router_passes_task_context_to_selector():
    provider = FakeProvider(FinalAnswer("Done"))
    received = {}

    def selector(goal, tools, history):
        received["goal"] = goal
        received["tools"] = tools
        received["history"] = history
        return "primary"

    router = ModelRouter(
        {"primary": provider, "backup": FakeProvider()},
        selector=selector,
    )

    router.next_step("Inspect project", [], [])

    assert received["goal"] == "Inspect project"
    assert received["tools"] == []
    assert received["history"] == []


def test_unknown_route_raises_provider_error():
    router = make_router(
        selector=lambda goal, tools, history: "missing"
    )

    with pytest.raises(ProviderError, match="unknown route"):
        router.next_step("Test", [], [])


@pytest.mark.parametrize("route", ["", "   ", None, 123])
def test_invalid_route_raises_provider_error(route):
    router = make_router(
        selector=lambda goal, tools, history: route
    )

    with pytest.raises(ProviderError, match="invalid provider route"):
        router.next_step("Test", [], [])


def test_router_requires_at_least_two_routes():
    with pytest.raises(ValueError, match="At least two"):
        ModelRouter(
            {"primary": FakeProvider()},
            selector=lambda goal, tools, history: "primary",
        )


def test_router_rejects_non_provider_entries():
    with pytest.raises(TypeError, match="must be a Provider"):
        ModelRouter(
            {"primary": FakeProvider(), "backup": object()},
            selector=lambda goal, tools, history: "primary",
        )


def test_router_requires_callable_selector():
    with pytest.raises(TypeError, match="selector must be callable"):
        ModelRouter(
            {"primary": FakeProvider(), "backup": FakeProvider()},
            selector="primary",
        )


def test_router_does_not_call_unselected_provider():
    first = FakeProvider(FinalAnswer("First"))
    second = FakeProvider(FinalAnswer("Second"))

    router = ModelRouter(
        {"first": first, "second": second},
        selector=lambda goal, tools, history: "first",
    )

    router.next_step("Test", [], [])

    assert first.calls == 1
    assert second.calls == 0


def test_router_rejects_non_mapping_providers():
    with pytest.raises(TypeError, match="providers must be a mapping"):
        ModelRouter(
            ["primary", "backup"],
            selector=lambda goal, tools, history: "primary",
        )


@pytest.mark.parametrize("route", ["", "   ", None, 123])
def test_router_rejects_invalid_provider_route_names(route):
    with pytest.raises(ValueError, match="route names"):
        ModelRouter(
            {
                route: FakeProvider(),
                "backup": FakeProvider(),
            },
            selector=lambda goal, tools, history: "backup",
        )


def test_router_rejects_duplicate_routes_after_normalization():
    with pytest.raises(ValueError, match="Duplicate provider route"):
        ModelRouter(
            {
                "primary": FakeProvider(),
                " primary ": FakeProvider(),
                "backup": FakeProvider(),
            },
            selector=lambda goal, tools, history: "primary",
        )


def test_router_rejects_invalid_selector_result_without_calling_provider():
    primary = FakeProvider()
    backup = FakeProvider()

    router = ModelRouter(
        {"primary": primary, "backup": backup},
        selector=lambda goal, tools, history: "   ",
    )

    with pytest.raises(ProviderError, match="invalid provider route"):
        router.next_step("Test", [], [])

    assert primary.calls == 0
    assert backup.calls == 0


def test_router_repr_lists_sorted_routes():
    router = make_router(
        providers={
            "zebra": FakeProvider(),
            "alpha": FakeProvider(),
        }
    )

    assert repr(router) == "ModelRouter(routes=(alpha, zebra))"


def test_router_strips_provider_route_names():
    primary = FakeProvider(FinalAnswer("Primary"))
    backup = FakeProvider(FinalAnswer("Backup"))

    router = ModelRouter(
        {
            " primary ": primary,
            "backup": backup,
        },
        selector=lambda goal, tools, history: "primary",
    )

    result = router.next_step("Test", [], [])

    assert result == FinalAnswer("Primary")
    assert primary.calls == 1
    assert backup.calls == 0
