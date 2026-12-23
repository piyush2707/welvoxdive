
"""Access the bundled WelvoxDive popup interface."""

from importlib.resources import files
from pathlib import Path


def get_popup_ui_directory() -> Path:
    """Return the installed directory containing popup UI assets."""
    return Path(str(files("welvoxdive.ui")))


def get_popup_ui_file(filename: str = "index.html") -> Path:
    """Return the path to a known popup UI asset."""
    allowed_files = {
        "index.html",
        "styles.css",
        "app.js",
    }

    if not isinstance(filename, str):
        raise TypeError("UI filename must be a string.")

    if filename not in allowed_files:
        raise ValueError("Unknown popup UI asset.")

    path = get_popup_ui_directory() / filename

    if not path.is_file():
        raise FileNotFoundError(f"Popup UI asset is missing: {filename}")

    return path
