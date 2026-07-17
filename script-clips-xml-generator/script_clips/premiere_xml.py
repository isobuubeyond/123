"""Reads an xmeml (Final Cut Pro XML) file exported from Premiere Pro and
extracts the source media (``<file>``) definitions referenced by the
script, so the generator can reuse Premiere's own metadata (pathurl,
frame rate, duration, ...) instead of guessing it.
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from .errors import PremiereXmlError


@dataclass
class SourceFile:
    file_id: str
    name: str
    fps: float
    ntsc: bool
    element: ET.Element  # the original, fully-populated <file> element


@dataclass
class PremiereProject:
    root: ET.Element
    files_by_id: dict[str, SourceFile]
    files_by_name: dict[str, SourceFile]
    sequence_fps: float
    sequence_ntsc: bool

    def resolve(self, source_name: str) -> SourceFile | None:
        key = _normalize_name(source_name)
        if key in self.files_by_name:
            return self.files_by_name[key]
        stem = os.path.splitext(key)[0]
        for name, source_file in self.files_by_name.items():
            if os.path.splitext(name)[0] == stem:
                return source_file
        return None


def _normalize_name(name: str) -> str:
    return name.strip().lower()


def _read_rate(rate_el: ET.Element | None) -> tuple[float, bool]:
    if rate_el is None:
        return 25.0, False
    timebase_el = rate_el.find("timebase")
    ntsc_el = rate_el.find("ntsc")
    timebase = float(timebase_el.text) if timebase_el is not None and timebase_el.text else 25.0
    ntsc = bool(ntsc_el is not None and (ntsc_el.text or "").strip().upper() == "TRUE")
    fps = timebase * 1000 / 1001 if ntsc else timebase
    return fps, ntsc


def load_premiere_xml(path: str) -> PremiereProject:
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        raise PremiereXmlError(f"Source XML is not well-formed: {exc}") from exc
    except OSError as exc:
        raise PremiereXmlError(f"Could not read source XML: {exc}") from exc

    root = tree.getroot()
    if root.tag != "xmeml":
        raise PremiereXmlError(
            f"Expected an <xmeml> root element (a Premiere 'Final Cut Pro XML' export), "
            f"got <{root.tag}>"
        )

    files_by_id: dict[str, SourceFile] = {}
    for file_el in root.iter("file"):
        file_id = file_el.get("id")
        if not file_id:
            continue
        name_el = file_el.find("name")
        has_name = name_el is not None and (name_el.text or "").strip()
        if file_id in files_by_id and not has_name:
            continue
        if not has_name:
            continue
        fps, ntsc = _read_rate(file_el.find("rate"))
        files_by_id[file_id] = SourceFile(
            file_id=file_id,
            name=name_el.text.strip(),
            fps=fps,
            ntsc=ntsc,
            element=file_el,
        )

    if not files_by_id:
        raise PremiereXmlError(
            "No <file> elements with names were found in the source XML -- "
            "make sure it was exported from Premiere via File > Export > Final Cut Pro XML"
        )

    files_by_name = {_normalize_name(f.name): f for f in files_by_id.values()}

    sequence_el = root.find(".//sequence")
    if sequence_el is not None:
        sequence_fps, sequence_ntsc = _read_rate(sequence_el.find("rate"))
    else:
        first = next(iter(files_by_id.values()))
        sequence_fps, sequence_ntsc = first.fps, first.ntsc

    return PremiereProject(
        root=root,
        files_by_id=files_by_id,
        files_by_name=files_by_name,
        sequence_fps=sequence_fps,
        sequence_ntsc=sequence_ntsc,
    )
