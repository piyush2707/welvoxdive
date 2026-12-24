# -*- mode: python ; coding: utf-8 -*-

"""
WelvoxDive macOS application build configuration.
"""

import os

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_submodules,
)


project_root = os.path.abspath(
    os.path.join(SPECPATH, "..")
)

entry_point = os.path.join(
    SPECPATH,
    "launcher.py"
)


# Collect desktop window dependencies.
webview_datas, webview_binaries, webview_hidden = (
    collect_all("webview")
)


# Collect application interface resources.
application_datas = collect_data_files(
    "welvoxdive",
    include_py_files=False
)


# Collect keyboard listener modules.
keyboard_hidden = collect_submodules("pynput")


a = Analysis(
    [entry_point],

    pathex=[
        project_root,
        os.path.join(project_root, "src"),
    ],

    binaries=webview_binaries,

    datas=(
        webview_datas
        + application_datas
    ),

    hiddenimports=(
        webview_hidden
        + keyboard_hidden
    ),

    hookspath=[],

    hooksconfig={},

    runtime_hooks=[],

    excludes=[
        "pytest",
        "unittest",
        "IPython",
        "notebook",
        "matplotlib",
        "tkinter",
    ],

    noarchive=False,
)


pyz = PYZ(a.pure)


exe = EXE(
    pyz,

    a.scripts,

    [],

    exclude_binaries=True,

    name="WelvoxDive",

    debug=False,

    bootloader_ignore_signals=False,

    strip=False,

    upx=False,

    console=False,

    disable_windowed_traceback=False,

    argv_emulation=False,

    target_arch=None,

    codesign_identity=None,

    entitlements_file=None,
)


coll = COLLECT(
    exe,

    a.binaries,

    a.datas,

    strip=False,

    upx=False,

    name="WelvoxDive",
)


app = BUNDLE(
    coll,

    name="WelvoxDive.app",

    icon=None,

    bundle_identifier="com.welvox.welvoxdive",

    info_plist={
        "CFBundleName": "WelvoxDive",
        "CFBundleDisplayName": "WelvoxDive",
        "CFBundleShortVersionString": "0.0.1",
        "CFBundleVersion": "1",
        "LSMinimumSystemVersion": "11.0",
        "NSHighResolutionCapable": True,
    },
)
