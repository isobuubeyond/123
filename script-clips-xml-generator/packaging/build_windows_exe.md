# Building a Windows .exe

The app has no third-party runtime dependencies (it only uses the
Python standard library: `tkinter`, `xml.etree.ElementTree`,
`argparse`, `dataclasses`), so packaging is a single `pip install` +
one PyInstaller command.

## One-time setup

```bash
python -m venv .venv
.venv\Scripts\activate          # on Windows
pip install pyinstaller
```

## Build

Run this from the `script-clips-xml-generator/` directory:

```bash
pyinstaller --noconfirm --onefile --windowed ^
    --name ScriptClipsXmlGenerator ^
    --specpath packaging ^
    main.py
```

(`^` is the Windows line-continuation character; use `\` on macOS/Linux
if you're building there instead.)

- `--onefile` produces a single `ScriptClipsXmlGenerator.exe`.
- `--windowed` suppresses the console window (the GUI has its own
  status/log panel, so a console isn't needed).
- The resulting executable is written to `dist/ScriptClipsXmlGenerator.exe`.

To reuse the checked-in spec file instead of regenerating it, run:

```bash
pyinstaller --noconfirm packaging/ScriptClipsXmlGenerator.spec
```

## Command-line build (no GUI)

The CLI (`script_clips/cli.py`) works the same way once packaged --
useful for scripting/batch conversion without opening the GUI:

```bash
ScriptClipsXmlGenerator.exe --script shots.txt --premiere-xml source.xml --output out.xml
```

(Building a separate console-mode exe for this requires dropping
`--windowed` and pointing PyInstaller at a small wrapper that calls
`script_clips.cli.main()` instead of `script_clips.gui.main()`.)
