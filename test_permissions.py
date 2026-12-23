def test_closing_an_app_always_requires_approval():
    action = Action(ActionKind.CLOSE_APP, "close the browser")

    assert action.is_sensitive

    for level in [PermissionLevel.ASK_FIRST, PermissionLevel.TRUSTED]:
        policy = PermissionPolicy(level)
        assert policy.check(action).decision is Decision.ASK
