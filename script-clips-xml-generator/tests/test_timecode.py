import unittest

from script_clips.errors import TimecodeError
from script_clips.timecode import frames_to_timecode, parse_timecode


class ParseTimecodeTests(unittest.TestCase):
    def test_hh_mm_ss_ms(self):
        self.assertEqual(parse_timecode("00:00:01.000", 25), 25)
        self.assertEqual(parse_timecode("00:01:00.500", 25), 1512)

    def test_mm_ss(self):
        self.assertEqual(parse_timecode("01:00", 25), 1500)

    def test_hh_mm_ss_ff(self):
        self.assertEqual(parse_timecode("00:00:01:05", 25), 30)

    def test_seconds_only(self):
        self.assertEqual(parse_timecode("2.5", 10), 25)

    def test_rejects_bad_field(self):
        with self.assertRaises(TimecodeError):
            parse_timecode("00:99:00", 25)

    def test_rejects_garbage(self):
        with self.assertRaises(TimecodeError):
            parse_timecode("not-a-timecode", 25)

    def test_rejects_empty(self):
        with self.assertRaises(TimecodeError):
            parse_timecode("   ", 25)

    def test_rejects_frame_field_overflow(self):
        with self.assertRaises(TimecodeError):
            parse_timecode("00:00:01:30", 25)

    def test_round_trip(self):
        frames = parse_timecode("00:01:02:10", 25)
        self.assertEqual(frames_to_timecode(frames, 25), "00:01:02:10")


if __name__ == "__main__":
    unittest.main()
