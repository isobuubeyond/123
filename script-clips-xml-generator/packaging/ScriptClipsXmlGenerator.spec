# PyInstaller spec for the Script Clips XML Generator desktop app.
# Build with: pyinstaller --noconfirm packaging/ScriptClipsXmlGenerator.spec
# (run from the script-clips-xml-generator/ directory)

# -*- mode: python ; coding: utf-8 -*-

import os

# Analysis() resolves relative script paths against this spec file's own
# directory, not the caller's working directory -- so this must point at
# main.py one level up, in the app root, regardless of where the
# `pyinstaller` command is invoked from.
app_root = os.path.join(SPECPATH, "..")

a = Analysis(
    [os.path.join(app_root, "main.py")],
    pathex=[app_root],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# Passing a.binaries/a.datas directly into EXE() (rather than to a
# separate COLLECT()) is what makes this a single-file ("--onefile")
# build -- there is no `onefile` kwarg on EXE() itself.
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ScriptClipsXmlGenerator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
