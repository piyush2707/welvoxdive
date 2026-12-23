from welvoxdive.desktop_platform import (
    DesktopPlatform,
    detect_platform,
)


def test_detect_windows():
    info = detect_platform(
        system="Windows",
        release="11",
        version="10.0",
        machine="AMD64",
    )

    assert info.platform is DesktopPlatform.WINDOWS
    assert info.is_supported is True
    assert info.release == "11"
    assert info.machine == "AMD64"


def test_detect_macos():
    info = detect_platform(
        system="Darwin",
        release="24.0",
        version="macOS",
        machine="arm64",
    )

    assert info.platform is DesktopPlatform.MACOS
    assert info.is_supported is True


def test_detect_linux():
    info = detect_platform(
        system="Linux",
        release="6.8",
        version="Ubuntu",
        machine="x86_64",
    )

    assert info.platform is DesktopPlatform.LINUX
    assert info.is_supported is True


def test_unknown_platform_is_not_supported():
    info = detect_platform(
        system="FreeBSD",
        release="14",
        version="",
        machine="x86_64",
    )

    assert info.platform is DesktopPlatform.UNKNOWN
    assert info.is_supported is False


def test_platform_detection_is_case_insensitive():
    info = detect_platform(
        system="  WINDOWS  ",
        release="11",
        version="",
        machine="AMD64",
    )

    assert info.platform is DesktopPlatform.WINDOWS
