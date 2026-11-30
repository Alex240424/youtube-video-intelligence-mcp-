"""Negative test matrix verifying error mappings and fault tolerance (Task T-27, TQ-4)."""

import unittest
from youtube_mcp.cache import MemoryCache
from youtube_mcp.fake_provider import FakeProvider
from youtube_mcp.models import ErrorCode, Video
from youtube_mcp.proposal_store import ProposalStore
from youtube_mcp.quota_guard import QuotaGuard
from youtube_mcp.similarity import rank_similar_videos
from youtube_mcp.tools import ToolRegistry


class TestNegativeMatrix(unittest.TestCase):
    """Exhaustive negative test suite mapped to TQ-4 requirements."""

    def setUp(self):
        self.provider = FakeProvider()
        self.quota_guard = QuotaGuard(daily_budget=10000)
        self.cache = MemoryCache()
        self.proposal_store = ProposalStore()

        self.registry = ToolRegistry(
            provider=self.provider,
            quota_guard=self.quota_guard,
            cache=self.cache,
            proposal_store=self.proposal_store,
        )

    def test_case_1_invalid_malformed_id(self):
        # Bad strings produce VALIDATION_ERROR and zero API calls
        bad_inputs = ["not-an-id", "", "   ", "http://google.com", "dQw4w9WgXcQ_extra"]
        for bad in bad_inputs:
            with self.subTest(bad=bad):
                initial_calls = self.provider.call_count
                resp = self.registry.dispatch("get_video_details", {"video": bad})
                self.assertFalse(resp.ok)
                self.assertEqual(resp.error["code"], ErrorCode.VALIDATION_ERROR.value)
                self.assertEqual(self.provider.call_count, initial_calls)

    def test_case_2_private_or_deleted_video(self):
        # Nonexistent video produces NOT_FOUND_OR_PRIVATE with clear message
        resp = self.registry.dispatch("get_video_details", {"video": "notfound111"})
        self.assertFalse(resp.ok)
        self.assertEqual(resp.error["code"], ErrorCode.NOT_FOUND_OR_PRIVATE.value)
        self.assertIn("not found or private", resp.error["message"].lower())

    def test_case_3_missing_tags_fallback(self):
        # Video without tags works via title and description
        seed_no_tags = Video(
            video_id="seednotags1",
            title="Astrophysics Black Holes",
            description="Gravitational singularities and event horizons.",
            tags=[],
            category_id="28",
            channel_id="UC_space",
            channel_title="Space",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=900,
        )
        cand = Video(
            video_id="candnotags1",
            title="Event Horizons and Black Holes in Space",
            description="Physics of black holes.",
            tags=[],
            category_id="28",
            channel_id="UC_space",
            channel_title="Space",
            published_at="2024-01-02T00:00:00Z",
            duration_seconds=950,
        )
        results = rank_similar_videos(seed_no_tags, [cand])
        self.assertEqual(len(results), 1)
        self.assertGreater(results[0].score, 0.5)

    def test_case_4_quota_exceeded(self):
        # Injected quotaExceeded returns QUOTA_EXCEEDED without infinite retries
        self.provider.inject_error("quotaExceeded")
        resp = self.registry.dispatch("get_video_details", {"video": "dQw4w9WgXcQ"})
        self.assertFalse(resp.ok)
        self.assertEqual(resp.error["code"], ErrorCode.QUOTA_EXCEEDED.value)
        self.assertFalse(resp.error["retryable"])

    def test_case_5_youtube_signup_required(self):
        # Playlist creation for account without channel returns YOUTUBE_SIGNUP_REQUIRED
        self.provider.inject_error("youtubeSignupRequired")
        self.provider.add_video(
            Video(
                video_id="testvid1111",
                title="Physics",
                channel_id="UC_p",
                channel_title="Phys",
                published_at="2024-01-01T00:00:00Z",
                duration_seconds=600,
            )
        )
        p = self.registry.dispatch("plan_playlist", {"topic": "Physics", "total_minutes": 10, "max_video_minutes": 10})
        prop_id = p.data["proposal_id"]

        resp = self.registry.dispatch("create_playlist", {"proposal_id": prop_id, "confirmed": True})
        self.assertFalse(resp.ok)
        self.assertEqual(resp.error["code"], ErrorCode.YOUTUBE_SIGNUP_REQUIRED.value)
        self.assertIn("YouTube channel", resp.error["message"])

    def test_case_6_rate_limiting(self):
        # Injected rateLimitExceeded returns RATE_LIMITED with retryable=True
        self.provider.inject_error("rateLimitExceeded")
        resp = self.registry.dispatch("get_video_details", {"video": "dQw4w9WgXcQ"})
        self.assertFalse(resp.ok)
        self.assertEqual(resp.error["code"], ErrorCode.RATE_LIMITED.value)
        self.assertTrue(resp.error["retryable"])


if __name__ == "__main__":
    unittest.main()
