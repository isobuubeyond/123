# PyInstaller spec for the Script Clips XML Generator desktop app.
# Build with: pyinstaller --noconfirm packaging/ScriptClipsXmlGenerator.spec
# (run from the script-clips-xml-generator/ directory)

# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ["main.py"],
    pathex=["."],
    hiddenimports=[],
    hookspath=[],
    excludes=[],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ScriptClipsXmlGenerator",
    console=False,
    onefile=True,
)
