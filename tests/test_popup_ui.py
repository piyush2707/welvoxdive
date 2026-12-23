from pathlib import Path

import pytest

from welvoxdive.popup_ui import (
    get_popup_ui_directory,
    get_popup_ui_file,
)


def test_popup_ui_directory_exists():
    directory = get_popup_ui_directory()

    assert directory.is_dir()


@pytest.mark.parametrize(
    "filename",
    ["index.html", "styles.css", "app.js"],
)
def test_popup_ui_assets_exist(filename):
    path = get_popup_ui_file(filename)

    assert path.is_file()
    assert path.stat().st_size > 0


def test_popup_html_contains_welvoxdive_branding():
    html = get_popup_ui_file().read_text(encoding="utf-8")

    assert "Welcome to WelvoxDive" in html
    assert "Your ideas are the destination" in html
    assert "Get started" in html
    assert "Riding into your workflow" in html
    assert "🏄" in html


def test_popup_html_loads_styles_and_script():
    html = get_popup_ui_file().read_text(encoding="utf-8")

    assert 'href="styles.css"' in html
    assert 'src="app.js"' in html


def test_styles_include_responsive_layout():
    css = get_popup_ui_file("styles.css").read_text(
        encoding="utf-8"
    )

    assert "@media" in css
    assert ".popup-window" in css
    assert ".welcome-panel" in css
    assert ".surf-scene" in css


def test_styles_include_interaction_panel():
    css = get_popup_ui_file("styles.css").read_text(
        encoding="utf-8"
    )

    assert ".interaction-panel" in css
    assert ".interaction-search" in css
    assert ".interaction-history" in css
    assert ".interaction-menu-button" in css
    assert "@keyframes panel-arrive" in css


def test_javascript_contains_popup_interactions():
    script = get_popup_ui_file("app.js").read_text(
        encoding="utf-8"
    )

    assert 'getElementById("get-started")' in script
    assert 'getElementById("stop-button")' in script
    assert "addEventListener" in script


def test_javascript_contains_toolbar_controls():
    script = get_popup_ui_file("app.js").read_text(
        encoding="utf-8"
    )

    assert "function openSearch()" in script
    assert "function openHistory()" in script
    assert "function openMenu()" in script
    assert "function closePanel()" in script
    assert "function openPanel(" in script


def test_javascript_supports_accessible_panels():
    script = get_popup_ui_file("app.js").read_text(
        encoding="utf-8"
    )

    assert 'setAttribute("role", "dialog")' in script
    assert 'setAttribute("aria-label", title)' in script
    assert 'event.key === "Escape"' in script
    assert 'setAttribute("aria-expanded"' in script


def test_javascript_supports_ocean_animation_controls():
    script = get_popup_ui_file("app.js").read_text(
        encoding="utf-8"
    )

    assert "setAnimationPaused" in script
    assert 'classList.toggle("is-paused"' in script
    assert '"visibilitychange"' in script


def test_unknown_ui_asset_is_rejected():
    with pytest.raises(ValueError):
        get_popup_ui_file("../secret.txt")


def test_non_string_ui_asset_is_rejected():
    with pytest.raises(TypeError):
        get_popup_ui_file(None)
