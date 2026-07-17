"""Timecode parsing and frame-accurate conversions.

Supported input forms (whitespace-trimmed, no brackets):

    HH:MM:SS:FF     classic Premiere timecode, FF = frame number
    HH:MM:SS.mmm    hours/minutes/seconds + milliseconds
    MM:SS.mmm
    MM:SS
    SS.mmm

All forms are converted to an absolute frame count at a given frame
rate, since that is what Premiere's xmeml ``in``/``out``/``start``/``end``
fields require.
"""

from __future__ import annotations

from .errors import TimecodeError


def parse_timecode(text: str, fps: float) -> int:
    """Parse a timecode string into an absolute frame count at ``fps``."""
    if fps <= 0:
        raise TimecodeError(f"Invalid frame rate: {fps!r}")

    raw = text.strip()
    if not raw:
        raise TimecodeError("Empty timecode")

    parts = raw.split(":")
    if not 1 <= len(parts) <= 4:
        raise TimecodeError(f"Cannot parse timecode {text!r}")

    frame_field = None
    frac_seconds = 0.0

    last = parts[-1]
    if "." in last:
        sec_str, ms_str = last.split(".", 1)
        if not sec_str or not sec_str.isdigit() or not ms_str.isdigit():
            raise TimecodeError(f"Cannot parse timecode {text!r}")
        ms_str = (ms_str + "000")[:3]
        frac_seconds = int(ms_str) / 1000.0
        parts[-1] = sec_str
    elif len(parts) == 4:
        if not last.isdigit():
            raise TimecodeError(f"Cannot parse timecode {text!r}")
        frame_field = int(last)
        parts = parts[:-1]

    if not all(p.isdigit() for p in parts):
        raise TimecodeError(f"Cannot parse timecode {text!r}")

    numeric = [int(p) for p in parts]
    while len(numeric) < 3:
        numeric.insert(0, 0)
    if len(numeric) != 3:
        raise TimecodeError(f"Cannot parse timecode {text!r}")

    hh, mm, ss = numeric
    if mm >= 60 or ss >= 60:
        raise TimecodeError(f"Timecode {text!r} has an out-of-range field")

    whole_seconds = hh * 3600 + mm * 60 + ss
    if frame_field is not None:
        if frame_field >= round(fps) and round(fps) > 0:
            raise TimecodeError(
                f"Timecode {text!r} has frame field {frame_field} >= fps {fps}"
            )
        return round(whole_seconds * fps) + frame_field

    return round((whole_seconds + frac_seconds) * fps)


def frames_to_timecode(frames: int, fps: float) -> str:
    """Render an absolute frame count as ``HH:MM:SS:FF`` for display."""
    if fps <= 0:
        raise TimecodeError(f"Invalid frame rate: {fps!r}")
    fps_int = max(1, round(fps))
    total_seconds, ff = divmod(frames, fps_int)
    hh, remainder = divmod(total_seconds, 3600)
    mm, ss = divmod(remainder, 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"
