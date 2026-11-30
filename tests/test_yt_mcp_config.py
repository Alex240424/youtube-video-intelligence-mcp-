"""Unit tests for yt_mcp configuration conforming to SPEC-L0-06."""

import unittest
from yt_mcp.config import load_config, Config
from yt_mcp.config.config import SimilarityWeightsConfig, QuotaConfig


class TestYtMcpConfig(unittest.TestCase):
    def test_default_config_loading(self):
        cfg = load_config()
        self.assertIsInstance(cfg, Config)
        self.assertEqual(cfg.quota.daily_budget, 10000)
        self.assertEqual(cfg.quota.costs.list, 1)
        self.assertEqual(cfg.quota.costs.search, 100)
        self.assertEqual(cfg.quota.costs.insert, 50)
        self.assertEqual(cfg.results.default, 10)
        self.assertEqual(cfg.results.max, 25)

    def test_weights_sum_validation(self):
        # Valid weights summing to 1.0
        w = SimilarityWeightsConfig(text=0.6, category=0.1, channel=0.1, duration=0.1, language=0.1)
        self.assertAlmostEqual(w.text + w.category + w.channel + w.duration + w.language, 1.0)

        # Invalid weights not summing to 1.0 should raise ValueError
        with self.assertRaises(ValueError):
            SimilarityWeightsConfig(text=0.5, category=0.1, channel=0.1, duration=0.1, language=0.1)

    def test_budget_maximum_constraint(self):
        # Quota budget cannot exceed 10000 (NFR-QUO-5)
        with self.assertRaises(ValueError):
            QuotaConfig(daily_budget=10001)


if __name__ == "__main__":
    unittest.main()
