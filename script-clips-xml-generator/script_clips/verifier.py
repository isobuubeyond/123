"""Cross-checks the parsed script against the built XML so the app can
show the user a concrete, visual integrity report rather than a silent
"success".
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from .script_parser import ScriptParseResult
from .xml_builder import BuildResult


@dataclass
class SectionReport:
    name: str
    script_clip_count: int
    xml_clip_count: int

    @property
    def match(self) -> bool:
        return self.script_clip_count == self.xml_clip_count


@dataclass
class VerificationReport:
    script_timestamp_count: int
    script_clip_count: int
    expected_timestamp_count: int
    parse_issues: list[str] = field(default_factory=list)
    build_issues: list[str] = field(default_factory=list)
    sections: list[SectionReport] = field(default_factory=list)
    xml_well_formed: bool = False
    xml_total_clipitems: int = 0
    xml_read_error: str | None = None

    @property
    def timestamp_count_consistent(self) -> bool:
        return self.script_timestamp_count == self.expected_timestamp_count

    @property
    def clip_counts_match(self) -> bool:
        return self.script_clip_count == self.xml_total_clipitems and all(
            s.match for s in self.sections
        )

    @property
    def ok(self) -> bool:
        return (
            not self.parse_issues
            and not self.build_issues
            and self.xml_well_formed
            and self.timestamp_count_consistent
            and self.clip_counts_match
        )


def _reread_clipitem_count(xml_path: str) -> tuple[bool, int, str | None]:
    try:
        tree = ET.parse(xml_path)
    except (ET.ParseError, OSError) as exc:
        return False, 0, str(exc)
    root = tree.getroot()
    if root.tag != "xmeml":
        return False, 0, f"Root element is <{root.tag}>, expected <xmeml>"
    return True, len(root.findall(".//clipitem")), None


def build_report(
    parse_result: ScriptParseResult,
    build_result: BuildResult,
    output_xml_path: str,
) -> VerificationReport:
    xml_well_formed, xml_total_clipitems, xml_read_error = _reread_clipitem_count(
        output_xml_path
    )

    report = VerificationReport(
        script_timestamp_count=parse_result.timestamp_count,
        script_clip_count=parse_result.clip_count,
        expected_timestamp_count=parse_result.clip_count * 2,
        parse_issues=[f"Line {i.line_no}: {i.message}" for i in parse_result.issues],
        build_issues=[f"[{i.section}] Line {i.line_no}: {i.message}" for i in build_result.issues],
        sections=[
            SectionReport(
                name=s.name,
                script_clip_count=s.script_clip_count,
                xml_clip_count=s.xml_clip_count,
            )
            for s in build_result.sections
        ],
        xml_well_formed=xml_well_formed,
        xml_total_clipitems=xml_total_clipitems,
        xml_read_error=xml_read_error,
    )
    return report
