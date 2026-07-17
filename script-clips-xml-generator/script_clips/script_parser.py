"""Parser for the plain-text clip script format.

Script format
-------------

    # lines starting with '#' are comments and are ignored
    SECTION: <section name>
    [IN_TIMECODE],[OUT_TIMECODE],<source video filename>
    [IN_TIMECODE],[OUT_TIMECODE],<source video filename>

    SECTION: <next section name>
    ...

* A ``SECTION:`` line starts a new section. Everything below it, up to
  the next ``SECTION:`` line, belongs to that section.
* Every clip line must contain exactly two bracketed timecodes -- the
  in-point and the out-point of the shot inside the *source* video --
  followed by the filename of that source video, exactly as it appears
  in the Premiere project (e.g. ``interview_01.mov``). Commas between
  the fields are optional; whitespace works too.
* Timecodes accept ``HH:MM:SS:FF``, ``HH:MM:SS.mmm``, ``MM:SS.mmm`` or
  ``MM:SS`` (see ``timecode.py``).
* Blank lines are ignored.

Every bracketed timecode token found in the file is counted, whether or
not the line it's on parses cleanly, so the app can show the user "N
timestamps found in the script" and flag any line that doesn't resolve
to a clean in/out pair.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_TOKEN_RE = re.compile(r"\[([^\[\]]+)\]")
_SECTION_RE = re.compile(r"^(?:SECTION\s*:?|##)\s*(.+)$", re.IGNORECASE)


@dataclass
class ClipRef:
    line_no: int
    section: str
    source_name: str
    in_tc: str
    out_tc: str


@dataclass
class Section:
    name: str
    clips: list[ClipRef] = field(default_factory=list)


@dataclass
class ParseIssue:
    line_no: int
    message: str
    raw_line: str


@dataclass
class ScriptParseResult:
    sections: list[Section]
    timestamp_count: int
    clip_count: int
    issues: list[ParseIssue]

    @property
    def ok(self) -> bool:
        return not self.issues


def parse_script(text: str) -> ScriptParseResult:
    sections: list[Section] = []
    issues: list[ParseIssue] = []
    timestamp_count = 0
    clip_count = 0
    current: Section | None = None

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        section_match = _SECTION_RE.match(line)
        if section_match:
            name = section_match.group(1).strip()
            if not name:
                issues.append(ParseIssue(line_no, "Section header has no name", raw_line))
                continue
            current = Section(name=name)
            sections.append(current)
            continue

        if line.startswith("#"):
            continue

        tokens = _TOKEN_RE.findall(line)
        timestamp_count += len(tokens)

        if current is None:
            issues.append(
                ParseIssue(line_no, "Clip line appears before any SECTION header", raw_line)
            )
            continue

        if len(tokens) != 2:
            issues.append(
                ParseIssue(
                    line_no,
                    f"Expected exactly 2 bracketed timecodes, found {len(tokens)}",
                    raw_line,
                )
            )
            continue

        source_name = _TOKEN_RE.sub("", line)
        source_name = source_name.strip(" ,\t")
        if not source_name:
            issues.append(ParseIssue(line_no, "Clip line has no source video name", raw_line))
            continue

        in_tc, out_tc = tokens
        current.clips.append(
            ClipRef(
                line_no=line_no,
                section=current.name,
                source_name=source_name,
                in_tc=in_tc.strip(),
                out_tc=out_tc.strip(),
            )
        )
        clip_count += 1

    if not sections:
        issues.append(ParseIssue(0, "No SECTION headers found in script", ""))

    return ScriptParseResult(
        sections=sections,
        timestamp_count=timestamp_count,
        clip_count=clip_count,
        issues=issues,
    )
