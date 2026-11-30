"""Unit tests for Engagement Analyzer with hand-computed expectations (Task T-14, FR-4, TQ-1)."""

import unittest
from youtube_mcp.models import UserItem, Video
from youtube_mcp.engagement import (
    analyze_user_engagement,
    compare_engagement_periods,
    EngagementAnalysis,
    PeriodComparison,
)


class TestEngagementAnalyzer(unittest.TestCase):
    """Test suite for top channels/categories, trends over time, duration stats, and period comparisons."""

    def setUp(self):
        # Hand-computed synthetic dataset
        # 4 items in Period A (Jan 2024), 4 items in Period B (Feb 2024)
        # Period A:
        # Item 1: Channel "UC_A", Cat "27" (Education), Duration 300s (5m), Added 2024-01-10
        # Item 2: Channel "UC_A", Cat "27" (Education), Duration 600s (10m), Added 2024-01-15
        # Item 3: Channel "UC_B", Cat "28" (Science),   Duration 900s (15m), Added 2024-01-20
        # Item 4: Channel "UC_C", Cat "10" (Music),     Duration 1200s (20m), Added 2024-01-25

        # Period B:
        # Item 5: Channel "UC_B", Cat "28" (Science),   Duration 600s (10m), Added 2024-02-05
        # Item 6: Channel "UC_B", Cat "28" (Science),   Duration 1200s (20m), Added 2024-02-10
        # Item 7: Channel "UC_B", Cat "28" (Science),   Duration 1800s (30m), Added 2024-02-15
        # Item 8: Channel "UC_D", Cat "27" (Education), Duration 2400s (40m), Added 2024-02-20

        self.items_a = [
            UserItem(kind="liked", item_id="v1", title="V1", channel_id="UC_A", category_id="27", duration_seconds=300, added_at="2024-01-10T12:00:00Z"),
            UserItem(kind="liked", item_id="v2", title="V2", channel_id="UC_A", category_id="27", duration_seconds=600, added_at="2024-01-15T12:00:00Z"),
            UserItem(kind="liked", item_id="v3", title="V3", channel_id="UC_B", category_id="28", duration_seconds=900, added_at="2024-01-20T12:00:00Z"),
            UserItem(kind="liked", item_id="v4", title="V4", channel_id="UC_C", category_id="10", duration_seconds=1200, added_at="2024-01-25T12:00:00Z"),
        ]

        self.items_b = [
            UserItem(kind="liked", item_id="v5", title="V5", channel_id="UC_B", category_id="28", duration_seconds=600, added_at="2024-02-05T12:00:00Z"),
            UserItem(kind="liked", item_id="v6", title="V6", channel_id="UC_B", category_id="28", duration_seconds=1200, added_at="2024-02-10T12:00:00Z"),
            UserItem(kind="liked", item_id="v7", title="V7", channel_id="UC_B", category_id="28", duration_seconds=1800, added_at="2024-02-15T12:00:00Z"),
            UserItem(kind="liked", item_id="v8", title="V8", channel_id="UC_D", category_id="27", duration_seconds=2400, added_at="2024-02-20T12:00:00Z"),
        ]

        self.all_items = self.items_a + self.items_b

    def test_hand_computed_channel_and_category_stats(self):
        # Testing Period A: 4 items total
        # Top Channels:
        # UC_A: count 2, share 2/4 = 0.50
        # UC_B: count 1, share 1/4 = 0.25
        # UC_C: count 1, share 1/4 = 0.25

        # Categories:
        # Cat 27 (Education): count 2, share 0.50
        # Cat 28 (Science): count 1, share 0.25
        # Cat 10 (Music): count 1, share 0.25

        # Durations: [300, 600, 900, 1200]
        # Mean = (300 + 600 + 900 + 1200) / 4 = 3000 / 4 = 750.0 seconds
        # Median = (600 + 900) / 2 = 750.0 seconds

        analysis = analyze_user_engagement(self.items_a, granularity="monthly")

        self.assertEqual(analysis.total_items, 4)

        # Verify channels
        top_chan = analysis.top_channels[0]
        self.assertEqual(top_chan["channel_id"], "UC_A")
        self.assertEqual(top_chan["count"], 2)
        self.assertAlmostEqual(top_chan["share"], 0.50, places=2)

        # Verify categories
        top_cat = analysis.top_categories[0]
        self.assertEqual(top_cat["category_id"], "27")
        self.assertEqual(top_cat["count"], 2)
        self.assertAlmostEqual(top_cat["share"], 0.50, places=2)

        # Verify duration stats
        self.assertAlmostEqual(analysis.duration_stats["mean_seconds"], 750.0)
        self.assertAlmostEqual(analysis.duration_stats["median_seconds"], 750.0)
        self.assertEqual(analysis.duration_stats["min_seconds"], 300)
        self.assertEqual(analysis.duration_stats["max_seconds"], 1200)

        # Buckets:
        # <5m (<=300s): 1 (v1)
        # 5-15m (301-900s): 2 (v2, v3)
        # 15-30m (901-1800s): 1 (v4)
        # 30m+ (>1800s): 0
        dist = analysis.duration_stats["distribution"]
        self.assertEqual(dist["under_5m"], 1)
        self.assertEqual(dist["5m_to_15m"], 2)
        self.assertEqual(dist["15m_to_30m"], 1)
        self.assertEqual(dist["over_30m"], 0)

        # Trend:
        # All 4 in "2024-01"
        self.assertEqual(analysis.trends[0]["bucket"], "2024-01")
        self.assertEqual(analysis.trends[0]["count"], 4)

    def test_period_comparison(self):
        # Compare Period A (Jan 2024) vs Period B (Feb 2024)
        # Channel UC_A: 50% in A -> 0% in B -> Delta = -0.50
        # Channel UC_B: 25% in A -> 75% in B -> Delta = +0.50
        # Category 28: 25% in A -> 75% in B -> Delta = +0.50
        # Durations in B: [600, 1200, 1800, 2400], Mean = 6000 / 4 = 1500.0s
        # Delta Mean Duration: 1500.0 - 750.0 = +750.0s

        comp = compare_engagement_periods(self.items_a, self.items_b)

        # Channel deltas
        chan_deltas = {d["channel_id"]: d["delta_share"] for d in comp.channel_deltas}
        self.assertAlmostEqual(chan_deltas["UC_A"], -0.50, places=2)
        self.assertAlmostEqual(chan_deltas["UC_B"], 0.50, places=2)

        # Duration delta
        self.assertAlmostEqual(comp.duration_delta["mean_seconds"], 750.0, places=2)

    def test_empty_period_does_not_crash(self):
        empty_analysis = analyze_user_engagement([])
        self.assertEqual(empty_analysis.total_items, 0)
        self.assertEqual(empty_analysis.top_channels, [])
        self.assertEqual(empty_analysis.top_categories, [])
        self.assertEqual(empty_analysis.duration_stats["mean_seconds"], 0.0)
        self.assertEqual(empty_analysis.duration_stats["median_seconds"], 0.0)

        comp = compare_engagement_periods([], self.items_a)
        self.assertEqual(comp.period_a_items, 0)
        self.assertEqual(comp.period_b_items, 4)


if __name__ == "__main__":
    unittest.main()
