import os
import unittest

from script_clips.errors import PremiereXmlError
from script_clips.premiere_xml import load_premiere_xml

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


class PremiereXmlTests(unittest.TestCase):
    def test_loads_files_and_rates(self):
        project = load_premiere_xml(os.path.join(FIXTURES, "sample_premiere_export.xml"))
        self.assertIn("intro_b_roll.mp4", project.files_by_name)
        self.assertIn("interview_01.mov", project.files_by_name)

        b_roll = project.files_by_name["intro_b_roll.mp4"]
        self.assertEqual(b_roll.fps, 25.0)
        self.assertFalse(b_roll.ntsc)

        interview = project.files_by_name["interview_01.mov"]
        self.assertAlmostEqual(interview.fps, 30 * 1000 / 1001)
        self.assertTrue(interview.ntsc)

    def test_resolve_is_case_insensitive(self):
        project = load_premiere_xml(os.path.join(FIXTURES, "sample_premiere_export.xml"))
        self.assertIsNotNone(project.resolve("INTRO_B_ROLL.MP4"))
        self.assertIsNone(project.resolve("does_not_exist.mp4"))

    def test_rejects_non_xmeml_root(self):
        path = os.path.join(FIXTURES, "_not_xmeml.xml")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("<not_xmeml></not_xmeml>")
        try:
            with self.assertRaises(PremiereXmlError):
                load_premiere_xml(path)
        finally:
            os.remove(path)

    def test_rejects_malformed_xml(self):
        path = os.path.join(FIXTURES, "_malformed.xml")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("<xmeml><unclosed>")
        try:
            with self.assertRaises(PremiereXmlError):
                load_premiere_xml(path)
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
