# Script Clips XML Generator

Turns a plain-text shot list (timestamps + source video names, grouped
into sections) into a **Premiere Pro-compatible XML** (`.xml`,
Final Cut Pro XML interchange format / "xmeml") that Premiere can
import directly, building each section as its own sequence of
back-to-back clips.

It reuses the source media metadata (file paths, frame rates,
durations) from an XML you've already exported out of Premiere, so the
generated clips point at your real media and match the project's frame
rate handling.

## How it works

1. **Export a source XML from Premiere**: `File > Export > Final Cut
   Pro XML...` with the bin/sequence containing the source videos used
   in your script. This gives the generator the `pathurl`, frame rate
   and duration of each source video.
2. **Write a shot-list script** (see format below) listing, for every
   clip, the in/out timecodes inside the source video and which file
   it comes from, grouped into named sections.
3. **Run the generator** (GUI or CLI). It parses the script, resolves
   each referenced video against the source XML, and writes a new XML
   with one `<sequence>` per section.
4. **Import the generated XML into Premiere**: `File > Import...` and
   select the output file. Each section appears as its own sequence.

## Script format

```
# Lines starting with '#' are comments and are ignored.
SECTION: <section name>
[IN_TIMECODE],[OUT_TIMECODE],<source video filename>
[IN_TIMECODE],[OUT_TIMECODE],<source video filename>

SECTION: <next section name>
...
```

- A `SECTION:` line (or `## <name>`) starts a new section. Every clip
  line below it belongs to that section until the next `SECTION:` line.
- Every clip line must contain **exactly two** bracketed timecodes --
  the in-point and out-point of the shot *inside the source video* --
  followed by the filename of that source video, exactly as it appears
  in the Premiere project (e.g. `interview_01.mov`). Commas between
  fields are optional; whitespace works too.
- Timecodes accept `HH:MM:SS:FF`, `HH:MM:SS.mmm`, `MM:SS.mmm` or
  `MM:SS`.

Example:

```
SECTION: Cold Open
[00:00:03.000],[00:00:08.000],intro_b_roll.mp4
[00:00:15.000],[00:00:22.500],interview_01.mov

SECTION: Act 1
[00:01:00.000],[00:01:10.000],interview_01.mov
[00:02:00.000],[00:02:12.000],intro_b_roll.mp4
```

See `tests/fixtures/sample_script.txt` and
`tests/fixtures/sample_premiere_export.xml` for a working example.

## Integrity verification

Every run produces a visual report (in the GUI) or a printed report
(CLI) that checks:

- **Timestamp count**: every bracketed timecode found in the script is
  counted, and compared against `2 x (successfully parsed clips)`. A
  mismatch means some line in the script didn't parse into a clean
  in/out pair -- that line is called out with its line number.
- **Source resolution**: every video name referenced in the script is
  checked against the source Premiere XML; unresolved names are
  reported by name and line number instead of silently being dropped.
- **Per-section clip counts**: the number of clips parsed for each
  section is compared against the number of `<clipitem>` elements
  actually written into that section's `<sequence>` in the output XML.
- **Output XML well-formedness**: the file that was just written is
  re-parsed from disk (not just checked in memory) to confirm it's
  valid XML with an `<xmeml>` root before being reported as a pass.

The run is only reported as **PASS** if all of the above line up.

## Running it

### GUI

```bash
python main.py
```

Pick the script file and the Premiere-exported source XML, click
**Generate Clips XML**, choose where to save the output, and read the
report shown in the window (per-section table + detail log, color
coded green/red).

### CLI

```bash
python -m script_clips.cli --script shots.txt --premiere-xml source.xml --output out.xml
```

Exits `0` on a passing report, `1` if the report has any issues, `2` on
a hard error (e.g. file not found).

### Tests

```bash
python -m unittest discover -s tests -t .
```

(from inside `script-clips-xml-generator/`; no third-party
dependencies required)

## Packaging as a Windows .exe

See [`packaging/build_windows_exe.md`](packaging/build_windows_exe.md)
-- it's a single PyInstaller command since the app only uses the
Python standard library.

## Project layout

```
script-clips-xml-generator/
  main.py                    # GUI entry point / PyInstaller target
  script_clips/
    timecode.py               # timecode <-> frame count conversion
    script_parser.py          # shot-list script parser
    premiere_xml.py           # reads the Premiere-exported source XML
    xml_builder.py             # builds the Premiere-compatible output XML
    verifier.py                 # cross-checks script vs. output XML
    cli.py                       # command-line interface
    gui.py                       # Tkinter desktop GUI
  tests/                      # unittest suite + sample fixtures
  packaging/                  # PyInstaller spec + build instructions
```
