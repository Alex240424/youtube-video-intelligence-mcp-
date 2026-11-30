"""System and E2E tests for ST-FR1..ST-FR5 through the MCP JSON-RPC interface (Task T-25, TQ-3)."""

import json
import unittest
from youtube_mcp.cache import MemoryCache
from youtube_mcp.proposal_store import ProposalStore
from youtube_mcp.quota_guard import QuotaGuard
from youtube_mcp.recorded_provider import RecordedProvider
from youtube_mcp.server import MCPServer
from youtube_mcp.tools import ToolRegistry


class TestMCPSystem(unittest.TestCase):
    """End-to-end system tests executing FR-1 through FR-5 via JSON-RPC 2.0 requests."""

    def setUp(self):
        self.provider = RecordedProvider()
        self.quota_guard = QuotaGuard(daily_budget=10000)
        self.cache = MemoryCache()
        self.proposal_store = ProposalStore()

        self.registry = ToolRegistry(
            provider=self.provider,
            quota_guard=self.quota_guard,
            cache=self.cache,
            proposal_store=self.proposal_store,
        )

        self.server = MCPServer(tool_registry=self.registry)

    def _call_tool(self, name: str, arguments: dict) -> dict:
        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        res = self.server.handle_jsonrpc(req)
        self.assertIn("result", res)
        content_text = res["result"]["content"][0]["text"]
        return json.loads(content_text)

    def test_st_fr1_find_similar_videos(self):
        # ST-FR1: Call find_similar_videos with a fixture video
        # Pass condition: Ranked list, seed excluded, scores descending
        result = self._call_tool("find_similar_videos", {"video": "synth_vid01", "limit": 5})
        self.assertTrue(result["ok"])
        data = result["data"]

        self.assertEqual(data["seed"]["video_id"], "synth_vid01")
        items = data["results"]
        self.assertGreater(len(items), 0)

        # Seed excluded
        self.assertNotIn("synth_vid01", [it["video_id"] for it in items])

        # Scores descending
        scores = [it["score"] for it in items]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_st_fr2_find_similar_channels(self):
        # ST-FR2: Call find_similar_channels with handle
        result = self._call_tool("find_similar_channels", {"channel": "@syntheticedu", "limit": 5})
        self.assertTrue(result["ok"])
        data = result["data"]
        self.assertEqual(data["seed"]["channel_id"], "UC_synth_educational")
        items = data["results"]
        self.assertGreater(len(items), 0)
        self.assertNotIn("UC_synth_educational", [it["channel_id"] for it in items])

    def test_st_fr3_recommend_videos(self):
        # ST-FR3: Call recommend_videos for fixture user
        result = self._call_tool("recommend_videos", {"limit": 5})
        self.assertTrue(result["ok"])
        data = result["data"]
        recs = data["recommendations"]
        self.assertGreater(len(recs), 0)
        # Liked videos from user library must be excluded
        liked_ids = {"synth_vid01", "synth_vid02"}
        for r in recs:
            self.assertNotIn(r["video_id"], liked_ids)

    def test_st_fr4_analyze_engagement(self):
        # ST-FR4: Call analyze_engagement
        result = self._call_tool("analyze_engagement", {"scope": "all"})
        self.assertTrue(result["ok"])
        data = result["data"]
        self.assertGreater(data["total_items"], 0)
        self.assertIn("top_channels", data)
        self.assertIn("top_categories", data)
        self.assertIn("duration_stats", data)

    def test_st_fr5_plan_and_create_playlist_two_step(self):
        # ST-FR5: plan_playlist, check constraints, then create_playlist with and without confirmation
        initial_pl_count = len(self.provider.created_playlists)

        # Step 1: Plan
        plan_res = self._call_tool(
            "plan_playlist",
            {
                "topic": "quantum physics",
                "total_minutes": 30,
                "max_video_minutes": 20,
                "language": "en",
            },
        )
        self.assertTrue(plan_res["ok"])
        proposal_id = plan_res["data"]["proposal_id"]
        self.assertEqual(plan_res["data"]["status"], "proposed")
        self.assertGreater(plan_res["data"]["video_count"], 0)

        # Confirm 0 writes occurred on provider
        self.assertEqual(len(self.provider.created_playlists), initial_pl_count)

        # Step 2a: Try create_playlist without confirmation -> MUST FAIL
        unconfirmed_res = self._call_tool("create_playlist", {"proposal_id": proposal_id, "confirmed": False})
        self.assertFalse(unconfirmed_res["ok"])
        self.assertEqual(len(self.provider.created_playlists), initial_pl_count)

        # Step 2b: Create playlist with confirmation -> MUST SUCCEED
        create_res = self._call_tool("create_playlist", {"proposal_id": proposal_id, "confirmed": True})
        self.assertTrue(create_res["ok"])
        self.assertIn("playlist_id", create_res["data"])
        self.assertIn("url", create_res["data"])
        self.assertEqual(len(self.provider.created_playlists), initial_pl_count + 1)


if __name__ == "__main__":
    unittest.main()
