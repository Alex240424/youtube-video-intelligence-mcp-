"""Unit tests for ISO 8601 Duration Parser (Task T-11, DR-6, TQ-1)."""

import unittest
from youtube_mcp.duration import parse_duration_seconds, DurationParseError


class TestDurationParser(unittest.TestCase):
    """Table-driven test suite for parsing YouTube ISO 8601 durations."""

    def test_duration_parsing_table(self):
        cases = [
            ("PT1H2M3S", 3723),
            ("PT15M", 900),
            ("PT45S", 45),
            ("PT2H", 7200),
            ("P1DT2H", 93600),
            ("PT1H30S", 3630),
            ("PT5M10S", 310),
        ]
        for iso_str, expected in cases:
            with self.subTest(iso_str=iso_str):
                self.assertEqual(parse_duration_seconds(iso_str), expected)

    def test_zero_or_live_treated_as_unknown(self):
        unknown_cases = [
            "PT0S",
            "P0D",
            "",
            None,
            "   ",
        ]
        for val in unknown_cases:
            with self.subTest(val=val):
                self.assertIsNone(parse_duration_seconds(val))

    def test_malformed_durations_raise_parse_error(self):
        malformed_cases = [
            "abc",
            "PT",
            "-PT5M",
            "123",
            "PT9999999999999999999999999999999999H",  # unreasonable
        ]
        for bad_str in malformed_cases:
            with self.subTest(bad_str=bad_str):
                with self.assertRaises(DurationParseError):
                    parse_duration_seconds(bad_str)


if __name__ == "__main__":
    unittest.main()
