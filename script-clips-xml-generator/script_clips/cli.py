"""Command-line entry point: generate a Premiere-compatible XML from a
script + a Premiere-exported source XML, and print an integrity report.

    python -m script_clips.cli --script shots.txt --premiere-xml source.xml --output out.xml
"""

from __future__ import annotations

import argparse
import sys

from .premiere_xml import load_premiere_xml
from .script_parser import parse_script
from .verifier import VerificationReport, build_report
from .xml_builder import build_output_xml, write


def run(script_path: str, premiere_xml_path: str, output_path: str) -> VerificationReport:
    with open(script_path, "r", encoding="utf-8") as handle:
        script_text = handle.read()

    parse_result = parse_script(script_text)
    project = load_premiere_xml(premiere_xml_path)
    build_result = build_output_xml(parse_result, project)
    write(build_result.xml_root, output_path)
    return build_report(parse_result, build_result, output_path)


def format_report(report: VerificationReport) -> str:
    lines: list[str] = []
    status = "PASS" if report.ok else "FAIL"
    lines.append(f"Status: {status}")
    lines.append(
        f"Timestamps found in script: {report.script_timestamp_count} "
        f"(expected {report.expected_timestamp_count} for {report.script_clip_count} clips) "
        f"-- {'consistent' if report.timestamp_count_consistent else 'INCONSISTENT'}"
    )
    lines.append(
        f"Clips parsed from script: {report.script_clip_count}  |  "
        f"Clip items written to XML: {report.xml_total_clipitems}  -- "
        f"{'MATCH' if report.clip_counts_match else 'MISMATCH'}"
    )
    lines.append(f"Output XML well-formed: {'yes' if report.xml_well_formed else 'no'}")
    if report.xml_read_error:
        lines.append(f"  XML read error: {report.xml_read_error}")

    if report.sections:
        lines.append("Sections:")
        for section in report.sections:
            mark = "OK" if section.match else "MISMATCH"
            lines.append(
                f"  - {section.name}: script={section.script_clip_count} "
                f"xml={section.xml_clip_count} [{mark}]"
            )

    if report.parse_issues:
        lines.append("Script parse issues:")
        lines.extend(f"  - {issue}" for issue in report.parse_issues)

    if report.build_issues:
        lines.append("Clip build issues:")
        lines.extend(f"  - {issue}" for issue in report.build_issues)

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True, help="Path to the shot list script (.txt)")
    parser.add_argument(
        "--premiere-xml", required=True, help="Path to the Premiere-exported source XML"
    )
    parser.add_argument("--output", required=True, help="Path to write the generated XML to")
    args = parser.parse_args(argv)

    try:
        report = run(args.script, args.premiere_xml, args.output)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(format_report(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
