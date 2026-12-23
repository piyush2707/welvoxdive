
import pytest

from welvoxdive.applications import AppSpec, ApplicationCatalog


def make_app(app_id="browser"):
    return AppSpec(
        app_id=app_id,
        display_name="Web Browser",
        executable="browser",
        arguments=("--private",),
    )


def test_create_application_spec():
    app = make_app()

    assert app.app_id == "browser"
    assert app.display_name == "Web Browser"
    assert app.executable == "browser"


def test_command_returns_safe_argument_sequence():
    app = make_app()

    assert app.command == ("browser", "--private")


def test_invalid_app_id_is_rejected():
    with pytest.raises(ValueError):
        make_app("Invalid ID")


@pytest.mark.parametrize("value", ["", "   ", None])
def test_invalid_display_name_is_rejected(value):
    with pytest.raises(ValueError):
        AppSpec("browser", value, "browser")


@pytest.mark.parametrize("value", ["", "   ", None])
def test_invalid_executable_is_rejected(value):
    with pytest.raises(ValueError):
        AppSpec("browser", "Browser", value)


def test_null_character_in_executable_is_rejected():
    with pytest.raises(ValueError):
        AppSpec("browser", "Browser", "browser\x00")


def test_arguments_must_be_tuple():
    with pytest.raises(TypeError):
        AppSpec("browser", "Browser", "browser", ["--private"])


def test_invalid_argument_is_rejected():
    with pytest.raises(ValueError):
        AppSpec("browser", "Browser", "browser", ("--safe", None))


def test_register_and_retrieve_application():
    catalog = ApplicationCatalog()
    app = make_app()

    catalog.register(app)

    assert catalog.get("browser") == app
    assert catalog.contains("browser")


def test_duplicate_application_is_rejected():
    catalog = ApplicationCatalog()
    catalog.register(make_app())

    with pytest.raises(ValueError):
        catalog.register(make_app())


def test_unknown_application_is_rejected():
    catalog = ApplicationCatalog()

    with pytest.raises(KeyError):
        catalog.get("unknown")


def test_catalog_lists_applications_in_sorted_order():
    catalog = ApplicationCatalog()
    catalog.register(make_app("z-editor"))
    catalog.register(make_app("a-browser"))

    result = catalog.list_applications()

    assert [app.app_id for app in result] == [
        "a-browser",
        "z-editor",
    ]


def test_catalog_rejects_non_app_spec():
    catalog = ApplicationCatalog()

    with pytest.raises(TypeError):
        catalog.register("browser")
