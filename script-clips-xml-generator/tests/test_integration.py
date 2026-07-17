import os
import tempfile
import unittest

from script_clips.cli import run

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


class IntegrationTests(unittest.TestCase):
    def test_full_pipeline_on_sample_fixtures(self):
        script_path = os.path.join(FIXTURES, "sample_script.txt")
        xml_path = os.path.join(FIXTURES, "sample_premiere_export.xml")

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "out.xml")
            report = run(script_path, xml_path, out_path)

            self.assertTrue(report.ok, report.parse_issues + report.build_issues)
            self.assertEqual(report.script_timestamp_count, 8)
            self.assertEqual(report.script_clip_count, 4)
            self.assertEqual(report.xml_total_clipitems, 4)
            self.assertTrue(os.path.exists(out_path))

            with open(out_path, "r", encoding="utf-8") as handle:
                content = handle.read()
            self.assertTrue(content.startswith('<?xml version="1.0" encoding="UTF-8"?>'))
            self.assertIn("<xmeml version=\"5\">", content)


if __name__ == "__main__":
    unittest.main()
