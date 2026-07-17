import os
import tempfile
import unittest

from script_clips.premiere_xml import load_premiere_xml
from script_clips.script_parser import parse_script
from script_clips.verifier import build_report
from script_clips.xml_builder import build_output_xml, write

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _load_project():
    return load_premiere_xml(os.path.join(FIXTURES, "sample_premiere_export.xml"))


class VerifierTests(unittest.TestCase):
    def test_clean_run_reports_ok(self):
        script = (
            "SECTION: Cold Open\n"
            "[00:00:03.000],[00:00:08.000],intro_b_roll.mp4\n"
            "[00:00:15.000],[00:00:22.500],interview_01.mov\n"
        )
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "out.xml")
            write(build_result.xml_root, out_path)
            report = build_report(parse_result, build_result, out_path)

        self.assertTrue(report.ok)
        self.assertTrue(report.timestamp_count_consistent)
        self.assertTrue(report.clip_counts_match)
        self.assertEqual(report.xml_total_clipitems, 2)
        self.assertEqual(report.script_timestamp_count, 4)

    def test_malformed_line_surfaces_as_inconsistent_timestamps(self):
        script = "SECTION: A\n[00:00:03.000],intro_b_roll.mp4\n"
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "out.xml")
            write(build_result.xml_root, out_path)
            report = build_report(parse_result, build_result, out_path)

        self.assertFalse(report.ok)
        self.assertEqual(report.script_timestamp_count, 1)
        self.assertEqual(report.expected_timestamp_count, 0)
        self.assertFalse(report.timestamp_count_consistent)

    def test_unmatched_source_surfaces_as_clip_count_mismatch(self):
        script = "SECTION: A\n[00:00:00.000],[00:00:01.000],missing.mp4\n"
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "out.xml")
            write(build_result.xml_root, out_path)
            report = build_report(parse_result, build_result, out_path)

        self.assertFalse(report.ok)
        self.assertEqual(report.script_clip_count, 1)
        self.assertEqual(report.xml_total_clipitems, 0)
        self.assertFalse(report.clip_counts_match)
        self.assertEqual(len(report.build_issues), 1)


if __name__ == "__main__":
    unittest.main()
