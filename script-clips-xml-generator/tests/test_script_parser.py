import unittest

from script_clips.script_parser import parse_script


class ScriptParserTests(unittest.TestCase):
    def test_parses_sections_and_clips(self):
        text = (
            "SECTION: Cold Open\n"
            "[00:00:03.000],[00:00:08.000],a.mp4\n"
            "[00:00:15.000],[00:00:22.500],b.mov\n"
            "\n"
            "SECTION: Act 1\n"
            "[00:01:00.000],[00:01:10.000],b.mov\n"
        )
        result = parse_script(text)
        self.assertEqual(result.timestamp_count, 6)
        self.assertEqual(result.clip_count, 3)
        self.assertEqual(len(result.sections), 2)
        self.assertEqual(result.sections[0].name, "Cold Open")
        self.assertEqual(len(result.sections[0].clips), 2)
        self.assertEqual(result.sections[1].name, "Act 1")
        self.assertEqual(len(result.sections[1].clips), 1)
        self.assertEqual(result.issues, [])
        self.assertTrue(result.ok)

    def test_ignores_comments_and_blank_lines(self):
        text = "# a comment\n\nSECTION: X\n# another comment\n[00:00:01.000],[00:00:02.000],a.mp4\n"
        result = parse_script(text)
        self.assertEqual(result.clip_count, 1)
        self.assertTrue(result.ok)

    def test_flags_wrong_timestamp_count_on_a_line(self):
        text = "SECTION: X\n[00:00:01.000],a.mp4\n"
        result = parse_script(text)
        self.assertEqual(result.timestamp_count, 1)
        self.assertEqual(result.clip_count, 0)
        self.assertEqual(len(result.issues), 1)
        self.assertIn("Expected exactly 2", result.issues[0].message)

    def test_flags_clip_before_section(self):
        text = "[00:00:01.000],[00:00:02.000],a.mp4\nSECTION: X\n"
        result = parse_script(text)
        self.assertEqual(len(result.issues), 1)
        self.assertIn("before any SECTION header", result.issues[0].message)

    def test_flags_missing_source_name(self):
        text = "SECTION: X\n[00:00:01.000],[00:00:02.000]\n"
        result = parse_script(text)
        self.assertEqual(result.clip_count, 0)
        self.assertTrue(any("no source video name" in i.message for i in result.issues))

    def test_flags_no_sections_at_all(self):
        result = parse_script("# just a comment\n")
        self.assertFalse(result.ok)
        self.assertIn("No SECTION headers", result.issues[0].message)

    def test_alternate_section_header_style(self):
        text = "## Cold Open\n[00:00:01.000],[00:00:02.000],a.mp4\n"
        result = parse_script(text)
        self.assertEqual(result.sections[0].name, "Cold Open")


if __name__ == "__main__":
    unittest.main()
