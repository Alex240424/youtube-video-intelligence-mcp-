"""Unit tests for Quota Guard and Ledger (Task T-16, NFR-QUO-1..5, TQ-6)."""

import unittest
from youtube_mcp.models import DomainError, ErrorCode, QuotaCostConfig
from youtube_mcp.quota_guard import QuotaGuard


class TestQuotaGuard(unittest.TestCase):
    """Test suite for quota estimation, budget checking, and ledger tracking."""

    def test_cost_estimation(self):
        costs = QuotaCostConfig()
        guard = QuotaGuard(daily_budget=10000, costs=costs)

        # Plan: 1 search (100) + 2 videos.list (2) + 1 playlist insert (50) + 5 item inserts (250)
        plan = {
            "search_list": 1,
            "videos_list": 2,
            "playlists_insert": 1,
            "playlist_items_insert": 5,
        }
        estimated = guard.estimate_cost(plan)
        # 100*1 + 1*2 + 50*1 + 50*5 = 100 + 2 + 50 + 250 = 402 units
        self.assertEqual(estimated, 402)

    def test_over_budget_workflow_rejected_before_any_call(self):
        # Budget = 100, spent = 90 -> remaining = 10
        # Workflow costs 1 search = 100
        guard = QuotaGuard(daily_budget=100, spent=90)
        self.assertEqual(guard.remaining_units, 10)

        plan = {"search_list": 1}

        with self.assertRaises(DomainError) as ctx:
            guard.check_budget(plan)
        self.assertEqual(ctx.exception.code, ErrorCode.QUOTA_BUDGET_EXCEEDED.value)

        # Confirm spent units remain unchanged
        self.assertEqual(guard.spent_units, 90)

    def test_record_spend_updates_ledger(self):
        guard = QuotaGuard(daily_budget=1000)
        self.assertEqual(guard.spent_units, 0)
        self.assertEqual(guard.remaining_units, 1000)

        guard.record_spend("videos_list", count=3)
        self.assertEqual(guard.spent_units, 3)
        self.assertEqual(guard.remaining_units, 997)

        guard.record_spend("search_list", count=1)
        self.assertEqual(guard.spent_units, 103)
        self.assertEqual(guard.remaining_units, 897)

    def test_cache_hits_cost_zero(self):
        guard = QuotaGuard(daily_budget=1000)
        guard.record_spend("cache_hit", count=10)
        self.assertEqual(guard.spent_units, 0)
        self.assertEqual(guard.remaining_units, 1000)


if __name__ == "__main__":
    unittest.main()
