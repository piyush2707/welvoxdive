import pytest

from welvoxdive.browser_automation import (
    BrowserAutomationController,
    BrowserOperation,
)
from welvoxdive.browser_adapter import BrowserAdapter
from welvoxdive.permissions import (
    Decision,
    PermissionLevel,
    PermissionPolicy,
)


class FakeBrowserAdapter(BrowserAdapter):
    """A browser adapter used only for automated tests."""

    def __init__(self, controller):
        super().__init__(controller)
        self.calls = []

    def navigate(self, url):
        self.calls.append(("navigate", url))
        return "navigated"

    def inspect(self, selector):
        self.calls.append(("inspect", selector))
        return "page inspected"

    def click(self, selector):
        self.calls.append(("click", selector))
        return "clicked"

    def type_text(self, selector, text):
        self.calls.append(("type_text", selector, text))
        return "text entered"


def make_controller(level=PermissionLevel.TRUSTED):
    policy = PermissionPolicy(level=level)
    return policy, BrowserAutomationController(policy)


def test_navigation_requires_explicit_approval():
    policy, controller = make_controller()

    result = controller.request_navigate("https://example.com")

    assert result.decision is Decision.ASK
    assert result.authorization_token is not None

    approved = controller.approve(result.authorization_token)

    assert approved.decision is Decision.ALLOW
    assert approved.authorization_token is not None


def test_navigation_can_be_rejected():
    _, controller = make_controller()

    result = controller.request_navigate("https://example.com")
    rejected = controller.reject(result.authorization_token)

    assert rejected.decision is Decision.DENY

    with pytest.raises(KeyError):
        controller.approve(result.authorization_token)


def test_page_inspection_is_allowed_in_trusted_mode():
    _, controller = make_controller()

    result = controller.request_inspect()

    assert result.decision is Decision.ALLOW
    assert result.approved


def test_page_inspection_supports_a_selector():
    _, controller = make_controller()

    result = controller.request_inspect("h1")

    assert result.decision is Decision.ALLOW
    assert result.approved


def test_click_requires_approval_even_in_trusted_mode():
    _, controller = make_controller()

    result = controller.request_click("#continue")

    assert result.decision is Decision.ASK
    assert result.authorization_token is not None


def test_typing_requires_approval_even_in_trusted_mode():
    _, controller = make_controller()

    result = controller.request_type_text("#search", "WelvoxDive")

    assert result.decision is Decision.ASK
    assert result.authorization_token is not None


def test_approved_click_can_be_executed():
    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    pending = controller.request_click("#continue")
    approved = controller.approve(pending.authorization_token)

    assert adapter.execute(approved) == "clicked"
    assert adapter.calls == [("click", "#continue")]


def test_approved_typing_can_be_executed():
    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    pending = controller.request_type_text("#search", "hello")
    approved = controller.approve(pending.authorization_token)

    assert adapter.execute(approved) == "text entered"
    assert adapter.calls == [("type_text", "#search", "hello")]


def test_approved_navigation_can_be_executed():
    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    pending = controller.request_navigate("https://example.com")
    approved = controller.approve(pending.authorization_token)

    assert adapter.execute(approved) == "navigated"
    assert adapter.calls == [
        ("navigate", "https://example.com")
    ]


def test_inspection_can_be_executed():
    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    result = controller.request_inspect("title")

    assert adapter.execute(result) == "page inspected"
    assert adapter.calls == [("inspect", "title")]


def test_authorization_is_single_use():
    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    pending = controller.request_inspect()
    adapter.execute(pending)

    with pytest.raises(PermissionError):
        adapter.execute(pending)


def test_authorization_cannot_be_used_for_another_operation():
    _, controller = make_controller()

    pending = controller.request_inspect()
    request = controller.consume_authorization(
        pending.authorization_token,
        BrowserOperation.INSPECT,
    )

    assert request.operation is BrowserOperation.INSPECT

    with pytest.raises(PermissionError):
        controller.consume_authorization(
            pending.authorization_token,
            BrowserOperation.CLICK,
        )


def test_emergency_stop_denies_new_requests():
    policy, controller = make_controller()
    policy.emergency_stop()

    result = controller.request_inspect()

    assert result.decision is Decision.DENY
    assert not result.approved


def test_emergency_stop_blocks_existing_authorizations():
    policy, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    result = controller.request_inspect()
    assert result.approved

    policy.emergency_stop()

    with pytest.raises(PermissionError):
        adapter.execute(result)


def test_emergency_stop_blocks_pending_approval():
    policy, controller = make_controller()

    pending = controller.request_navigate("https://example.com")
    policy.emergency_stop()

    approved = controller.approve(pending.authorization_token)

    assert approved.decision is Decision.DENY
    assert not approved.approved


@pytest.mark.parametrize(
    "url",
    [
        "",
        "example.com",
        "ftp://example.com",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://",
        "https://user:password@example.com",
    ],
)
def test_invalid_urls_are_rejected(url):
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_navigate(url)


def test_non_string_url_is_rejected():
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_navigate(None)


@pytest.mark.parametrize(
    "selector",
    [
        "",
        "   ",
        None,
        "\x00",
    ],
)
def test_invalid_click_selectors_are_rejected(selector):
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_click(selector)


def test_invalid_inspection_selector_is_rejected():
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_inspect("")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "\x00",
        None,
    ],
)
def test_invalid_text_is_rejected(text):
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_type_text("#search", text)


def test_text_over_limit_is_rejected():
    _, controller = make_controller()

    with pytest.raises(ValueError):
        controller.request_type_text("#search", "a" * 10001)


def test_ask_first_mode_requires_approval_for_inspection():
    _, controller = make_controller(PermissionLevel.ASK_FIRST)

    result = controller.request_inspect()

    assert result.decision is Decision.ASK


def test_chat_only_mode_denies_inspection():
    _, controller = make_controller(PermissionLevel.CHAT_ONLY)

    result = controller.request_inspect()

    assert result.decision is Decision.DENY


def test_adapter_rejects_unapproved_result():
    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    pending = controller.request_click("#continue")

    with pytest.raises(PermissionError):
        adapter.execute(pending)


def test_adapter_rejects_fabricated_result():
    from welvoxdive.browser_automation import BrowserResult

    _, controller = make_controller()
    adapter = FakeBrowserAdapter(controller)

    fake = BrowserResult(
        decision=Decision.ALLOW,
        operation=BrowserOperation.CLICK,
        reason="fabricated",
        authorization_token="fake-token",
    )

    with pytest.raises(PermissionError):
        adapter.execute(fake)


def test_adapter_requires_controller():
    with pytest.raises(TypeError):
        FakeBrowserAdapter(None)


def test_browser_adapter_is_abstract():
    _, controller = make_controller()

    with pytest.raises(TypeError):
        BrowserAdapter(controller)
