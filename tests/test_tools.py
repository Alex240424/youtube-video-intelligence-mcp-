"""Unit tests for MCP tool handlers, schema validation, and execution (Task T-24, IF-2..5, FR-0.2)."""

import unittest
from youtube_mcp.cache import MemoryCache
from youtube_mcp.fake_provider import FakeProvider
from youtube_mcp.models import Video, ErrorCode
from youtube_mcp.proposal_store import ProposalStore
from youtube_mcp.quota_guard import QuotaGuard
from youtube_mcp.tools import ToolRegistry


class TestTools(unittest.TestCase):
    """Test suite for MCP tool handlers, schemas, and error responses."""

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

        # Seed fixture video
        self.vid = Video(
            video_id="seed1234567",
            title="Quantum Physics 101",
            description="Introduction to quantum physics.",
            tags=["physics", "quantum"],
            category_id="28",
            channel_id="UC_phys",
            channel_title="Physics Channel",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=600,
        )
        self.provider.add_video(self.vid)

    def test_get_video_details_success(self):
        resp = self.registry.dispatch("get_video_details", {"video": "seed1234567"})
        self.assertTrue(resp.ok)
        self.assertIsNotNone(resp.data)
        self.assertEqual(resp.data["video_id"], "seed1234567")
        self.assertGreater(resp.quota.remaining_units, 0)

    def test_get_video_details_invalid_parameter(self):
        resp = self.registry.dispatch("get_video_details", {"video": "bad-id"})
        self.assertFalse(resp.ok)
        self.assertIsNotNone(resp.error)
        self.assertEqual(resp.error["code"], ErrorCode.VALIDATION_ERROR.value)

    def test_plan_playlist_read_only_and_proposal_creation(self):
        for i in range(5):
            self.provider.add_video(
                Video(
                    video_id=f"pl_vid_{i:04d}__",
                    title=f"Quantum Computing Part {i}",
                    tags=["quantum", "computing"],
                    category_id="28",
                    channel_id="UC_phys",
                    channel_title="Physics",
                    published_at="2024-01-01T00:00:00Z",
                    duration_seconds=600,
                )
            )

        resp = self.registry.dispatch(
            "plan_playlist",
            {
                "topic": "quantum computing",
                "total_minutes": 30,
                "max_video_minutes": 15,
                "language": "en",
            },
        )
        self.assertTrue(resp.ok)
        self.assertIn("proposal_id", resp.data)
        self.assertEqual(resp.data["status"], "proposed")
        self.assertEqual(self.provider.call_count, 1)  # Reads only!

    def test_create_playlist_confirmation_guard(self):
        # 1. Calling create_playlist with confirmed=False fails
        resp = self.registry.dispatch(
            "create_playlist",
            {"proposal_id": "prop_nonexistent", "confirmed": False},
        )
        self.assertFalse(resp.ok)
        self.assertEqual(resp.error["code"], ErrorCode.PROPOSAL_INVALID.value)

    def test_get_quota_status(self):
        resp = self.registry.dispatch("get_quota_status", {})
        self.assertTrue(resp.ok)
        self.assertEqual(resp.data["daily_budget"], 10000)
        self.assertEqual(resp.data["spent_units"], 0)


if __name__ == "__main__":
    unittest.main()
