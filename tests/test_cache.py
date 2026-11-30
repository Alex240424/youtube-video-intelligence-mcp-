"""Unit tests for In-Memory TTL Cache (Task T-17, NFR-QUO-3, ADR-007)."""

import time
import unittest
from youtube_mcp.cache import MemoryCache


class TestCache(unittest.TestCase):
    """Test suite for cache operations, TTL expiration, and key formatting."""

    def test_cache_set_and_get(self):
        cache = MemoryCache(default_ttl=3600)
        cache.set("videos_list", {"video_id": "vid123"}, {"title": "Hello World"})

        val = cache.get("videos_list", {"video_id": "vid123"})
        self.assertIsNotNone(val)
        self.assertEqual(val["title"], "Hello World")
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 0)

    def test_cache_miss(self):
        cache = MemoryCache()
        val = cache.get("videos_list", {"video_id": "nonexistent"})
        self.assertIsNone(val)
        self.assertEqual(cache.misses, 1)

    def test_cache_expiry(self):
        # Short TTL = 0.05 seconds
        cache = MemoryCache(default_ttl=0.05)
        cache.set("search_list", {"q": "python"}, ["result1"])

        # Immediately available
        self.assertIsNotNone(cache.get("search_list", {"q": "python"}))

        # Wait past TTL
        time.sleep(0.06)
        self.assertIsNone(cache.get("search_list", {"q": "python"}))

    def test_key_normalization_order_independence(self):
        cache = MemoryCache()
        # Different dictionary key insertion orders must map to identical cache entry
        cache.set("test_method", {"a": 1, "b": 2}, "cached_val")
        val = cache.get("test_method", {"b": 2, "a": 1})
        self.assertEqual(val, "cached_val")


if __name__ == "__main__":
    unittest.main()
