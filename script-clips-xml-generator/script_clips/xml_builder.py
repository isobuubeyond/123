"""Builds a Premiere Pro-compatible xmeml document from a parsed script,
reusing the ``<file>`` definitions pulled from a Premiere-exported XML.

One ``<sequence>`` is created per script section (so each section shows
up as its own sequence, inside a "Generated Sequences" bin, when the
XML is imported into Premiere) and clips are laid back-to-back on a
single video track in the order they appear in the script.
"""

from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from .errors import TimecodeError
from .premiere_xml import PremiereProject
from .script_parser import ScriptParseResult
from .timecode import parse_timecode

XML_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'


@dataclass
class BuildIssue:
    section: str
    line_no: int
    message: str


@dataclass
class BuiltSection:
    name: str
    script_clip_count: int
    xml_clip_count: int


@dataclass
class BuildResult:
    xml_root: ET.Element
    sections: list[BuiltSection] = field(default_factory=list)
    built_clip_count: int = 0
    issues: list[BuildIssue] = field(default_factory=list)


def _rate_element(fps: float, ntsc: bool) -> ET.Element:
    rate_el = ET.Element("rate")
    timebase_el = ET.SubElement(rate_el, "timebase")
    timebase_el.text = str(round(fps * 1001 / 1000)) if ntsc else str(round(fps))
    ntsc_el = ET.SubElement(rate_el, "ntsc")
    ntsc_el.text = "TRUE" if ntsc else "FALSE"
    return rate_el


def build_output_xml(parse_result: ScriptParseResult, project: PremiereProject) -> BuildResult:
    xmeml = ET.Element("xmeml", {"version": "5"})
    project_el = ET.SubElement(xmeml, "project")
    ET.SubElement(project_el, "name").text = "Generated Clips"
    children_el = ET.SubElement(project_el, "children")
    bin_el = ET.SubElement(children_el, "bin")
    ET.SubElement(bin_el, "name").text = "Generated Sequences"
    bin_children_el = ET.SubElement(bin_el, "children")

    result = BuildResult(xml_root=xmeml)
    emitted_file_ids: set[str] = set()
    clipitem_counter = 0
    sequence_counter = 0

    for section in parse_result.sections:
        sequence_counter += 1
        sequence_el = ET.SubElement(
            bin_children_el, "sequence", {"id": f"sequence-{sequence_counter}"}
        )
        ET.SubElement(sequence_el, "name").text = section.name
        duration_el = ET.SubElement(sequence_el, "duration")
        sequence_el.append(_rate_element(project.sequence_fps, project.sequence_ntsc))
        media_el = ET.SubElement(sequence_el, "media")
        video_el = ET.SubElement(media_el, "video")
        track_el = ET.SubElement(video_el, "track")

        running_position = 0
        xml_clip_count = 0

        for clip in section.clips:
            source_file = project.resolve(clip.source_name)
            if source_file is None:
                result.issues.append(
                    BuildIssue(
                        section.name,
                        clip.line_no,
                        f"No source video named {clip.source_name!r} found in the Premiere XML",
                    )
                )
                continue

            try:
                in_frames = parse_timecode(clip.in_tc, source_file.fps)
                out_frames = parse_timecode(clip.out_tc, source_file.fps)
            except TimecodeError as exc:
                result.issues.append(BuildIssue(section.name, clip.line_no, str(exc)))
                continue

            if out_frames <= in_frames:
                result.issues.append(
                    BuildIssue(
                        section.name,
                        clip.line_no,
                        f"Out point ({clip.out_tc}) is not after in point ({clip.in_tc})",
                    )
                )
                continue

            native_duration = out_frames - in_frames
            duration_seconds = native_duration / source_file.fps
            seq_duration = max(1, round(duration_seconds * project.sequence_fps))

            clipitem_counter += 1
            clipitem_el = ET.SubElement(
                track_el, "clipitem", {"id": f"clipitem-{clipitem_counter}"}
            )
            ET.SubElement(clipitem_el, "name").text = source_file.name
            ET.SubElement(clipitem_el, "duration").text = str(native_duration)
            clipitem_el.append(_rate_element(source_file.fps, source_file.ntsc))
            ET.SubElement(clipitem_el, "start").text = str(running_position)
            ET.SubElement(clipitem_el, "end").text = str(running_position + seq_duration)
            ET.SubElement(clipitem_el, "in").text = str(in_frames)
            ET.SubElement(clipitem_el, "out").text = str(out_frames)

            if source_file.file_id in emitted_file_ids:
                ET.SubElement(clipitem_el, "file", {"id": source_file.file_id})
            else:
                clipitem_el.append(copy.deepcopy(source_file.element))
                emitted_file_ids.add(source_file.file_id)

            running_position += seq_duration
            xml_clip_count += 1
            result.built_clip_count += 1

        duration_el.text = str(running_position)
        result.sections.append(
            BuiltSection(
                name=section.name,
                script_clip_count=len(section.clips),
                xml_clip_count=xml_clip_count,
            )
        )

    return result


def serialize(root: ET.Element) -> str:
    ET.indent(root, space="    ")
    body = ET.tostring(root, encoding="unicode")
    return XML_DECLARATION + body + "\n"


def write(root: ET.Element, path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(serialize(root))
