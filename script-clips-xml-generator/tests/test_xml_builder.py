import os
import unittest
import xml.etree.ElementTree as ET

from script_clips.premiere_xml import load_premiere_xml
from script_clips.script_parser import parse_script
from script_clips.xml_builder import build_output_xml, serialize

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _load_project():
    return load_premiere_xml(os.path.join(FIXTURES, "sample_premiere_export.xml"))


class XmlBuilderTests(unittest.TestCase):
    def test_builds_one_sequence_per_section_with_matching_clip_counts(self):
        script = (
            "SECTION: Cold Open\n"
            "[00:00:03.000],[00:00:08.000],intro_b_roll.mp4\n"
            "[00:00:15.000],[00:00:22.500],interview_01.mov\n"
            "\n"
            "SECTION: Act 1\n"
            "[00:01:00.000],[00:01:10.000],interview_01.mov\n"
        )
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        self.assertEqual(build_result.issues, [])
        self.assertEqual(build_result.built_clip_count, 3)
        self.assertEqual(len(build_result.sections), 2)
        self.assertEqual(build_result.sections[0].xml_clip_count, 2)
        self.assertEqual(build_result.sections[1].xml_clip_count, 1)

        xml_str = serialize(build_result.xml_root)
        self.assertTrue(xml_str.startswith('<?xml version="1.0" encoding="UTF-8"?>'))
        self.assertIn("<!DOCTYPE xmeml>", xml_str)

        root = ET.fromstring(xml_str.split("\n", 2)[-1])
        self.assertEqual(root.tag, "xmeml")
        self.assertEqual(len(root.findall(".//clipitem")), 3)
        self.assertEqual(len(root.findall(".//sequence")), 2)

    def test_first_file_reference_is_full_later_ones_are_short(self):
        script = (
            "SECTION: A\n"
            "[00:00:00.000],[00:00:01.000],intro_b_roll.mp4\n"
            "[00:00:01.000],[00:00:02.000],intro_b_roll.mp4\n"
        )
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        file_elements = build_result.xml_root.findall(".//clipitem/file")
        self.assertEqual(len(file_elements), 2)
        self.assertIsNotNone(file_elements[0].find("name"))
        self.assertIsNone(file_elements[1].find("name"))
        self.assertEqual(file_elements[0].get("id"), file_elements[1].get("id"))

    def test_flags_unmatched_source_video(self):
        script = "SECTION: A\n[00:00:00.000],[00:00:01.000],missing.mp4\n"
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        self.assertEqual(build_result.built_clip_count, 0)
        self.assertEqual(len(build_result.issues), 1)
        self.assertIn("No source video named", build_result.issues[0].message)

    def test_flags_invalid_range(self):
        script = "SECTION: A\n[00:00:05.000],[00:00:01.000],intro_b_roll.mp4\n"
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        self.assertEqual(build_result.built_clip_count, 0)
        self.assertIn("not after in point", build_result.issues[0].message)

    def test_clips_are_placed_back_to_back_on_timeline(self):
        script = (
            "SECTION: A\n"
            "[00:00:00.000],[00:00:02.000],intro_b_roll.mp4\n"
            "[00:00:02.000],[00:00:05.000],intro_b_roll.mp4\n"
        )
        parse_result = parse_script(script)
        project = _load_project()
        build_result = build_output_xml(parse_result, project)

        clipitems = build_result.xml_root.findall(".//clipitem")
        first_end = int(clipitems[0].find("end").text)
        second_start = int(clipitems[1].find("start").text)
        self.assertEqual(first_end, second_start)


if __name__ == "__main__":
    unittest.main()
