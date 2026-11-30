"""Unit tests for Input Validator (Task T-10, FR-0.1, FR-1.1, FR-2.1, TQ-1, TQ-4)."""

import unittest
from youtube_mcp.validator import (
    parse_video_ref,
    parse_channel_ref,
    validate_limit,
    validate_constraints,
    validate_proposal_id,
    validate_scope,
)
from youtube_mcp.models import DomainError, ErrorCode


class TestInputValidator(unittest.TestCase):
    """Table-driven test suite for all input validation routines."""

    def test_parse_video_ref_valid(self):
        valid_cases = [
            ("dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("http://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10s", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ?si=abcdef123456", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/v/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ]
        for input_val, expected in valid_cases:
            with self.subTest(input_val=input_val):
                res = parse_video_ref(input_val)
                self.assertEqual(res, expected)

    def test_parse_video_ref_invalid(self):
        invalid_cases = [
            "",
            "   ",
            "not-an-id",
            "12345",
            "dQw4w9WgXcQextra",
            "https://google.com",
            "https://youtube.com/watch?v=short",
            "https://youtu.be/",
            None,
            12345,
            {"url": "dQw4w9WgXcQ"},
        ]
        for input_val in invalid_cases:
            with self.subTest(input_val=input_val):
                with self.assertRaises(DomainError) as ctx:
                    parse_video_ref(input_val)
                self.assertEqual(ctx.exception.code, ErrorCode.VALIDATION_ERROR.value)
                self.assertIn("video", ctx.exception.details.get("field", ""))

    def test_parse_channel_ref_valid(self):
        valid_cases = [
            ("UC_x5XG1OV2P6uZZ5FSM9Ttw", ("id", "UC_x5XG1OV2P6uZZ5FSM9Ttw")),
            ("@veritasium", ("handle", "veritasium")),
            ("veritasium", ("handle", "veritasium")),
            ("https://www.youtube.com/channel/UC_x5XG1OV2P6uZZ5FSM9Ttw", ("id", "UC_x5XG1OV2P6uZZ5FSM9Ttw")),
            ("https://www.youtube.com/@veritasium", ("handle", "veritasium")),
            ("http://youtube.com/@3blue1brown?sub_confirmation=1", ("handle", "3blue1brown")),
        ]
        for input_val, expected in valid_cases:
            with self.subTest(input_val=input_val):
                kind, val = parse_channel_ref(input_val)
                self.assertEqual((kind, val), expected)

    def test_parse_channel_ref_invalid(self):
        invalid_cases = [
            "",
            "   ",
            "https://google.com",
            "https://youtube.com/invalid/path",
            None,
            999,
        ]
        for input_val in invalid_cases:
            with self.subTest(input_val=input_val):
                with self.assertRaises(DomainError) as ctx:
                    parse_channel_ref(input_val)
                self.assertEqual(ctx.exception.code, ErrorCode.VALIDATION_ERROR.value)
                self.assertIn("channel", ctx.exception.details.get("field", ""))

    def test_validate_limit(self):
        self.assertEqual(validate_limit(None, default=10), 10)
        self.assertEqual(validate_limit(1), 1)
        self.assertEqual(validate_limit(25), 25)
        self.assertEqual(validate_limit(50), 50)
        self.assertEqual(validate_limit("20"), 20)

        invalid_limits = [0, -5, 51, 100, "abc", None if False else -1]
        for bad_limit in invalid_limits:
            with self.subTest(bad_limit=bad_limit):
                with self.assertRaises(DomainError) as ctx:
                    validate_limit(bad_limit)
                self.assertEqual(ctx.exception.code, ErrorCode.VALIDATION_ERROR.value)
                self.assertIn("limit", ctx.exception.details.get("field", ""))

    def test_validate_constraints_valid(self):
        c = validate_constraints(
            topic="Quantum Computing",
            total_minutes=120,
            max_video_minutes=20,
            language="en"
        )
        self.assertEqual(c.topic, "Quantum Computing")
        self.assertEqual(c.total_minutes, 120)
        self.assertEqual(c.max_video_minutes, 20)
        self.assertEqual(c.language, "en")

    def test_validate_constraints_invalid(self):
        # max_video_minutes > total_minutes
        with self.assertRaises(DomainError) as ctx:
            validate_constraints("Math", total_minutes=30, max_video_minutes=45)
        self.assertEqual(ctx.exception.code, ErrorCode.VALIDATION_ERROR.value)

        # empty topic
        with self.assertRaises(DomainError):
            validate_constraints("", total_minutes=60, max_video_minutes=15)

        # non-positive minutes
        with self.assertRaises(DomainError):
            validate_constraints("Science", total_minutes=0, max_video_minutes=15)
        with self.assertRaises(DomainError):
            validate_constraints("Science", total_minutes=60, max_video_minutes=-5)

    def test_validate_proposal_id(self):
        self.assertEqual(validate_proposal_id("prop_12345678-abcd"), "prop_12345678-abcd")
        with self.assertRaises(DomainError):
            validate_proposal_id("")
        with self.assertRaises(DomainError):
            validate_proposal_id("invalid_id")

    def test_validate_scope(self):
        self.assertEqual(validate_scope("all"), "all")
        self.assertEqual(validate_scope("likes"), "likes")
        self.assertEqual(validate_scope("subscriptions"), "subscriptions")
        self.assertEqual(validate_scope("playlists"), "playlists")
        with self.assertRaises(DomainError):
            validate_scope("invalid_scope")


if __name__ == "__main__":
    unittest.main()
