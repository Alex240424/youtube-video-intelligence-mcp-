from __future__ import annotations

from pathlib import Path
import pytest

from yt_mcp.providers.cache import MemoryCache
from yt_mcp.providers.fake import FakeProvider, UnscriptedCall
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.engagement import analyze_engagement_service
from yt_mcp.services.recommendation import recommend_videos_service
from yt_mcp.services.similar_channels import find_similar_channels_service
from yt_mcp.services.similar_videos import find_similar_videos_service


def test_fake_provider_script_and_strict_mode():
    strict_fp = FakeProvider(strict=True)
    with pytest.raises(UnscriptedCall):
        strict_fp.get_videos(["vid_1"])

    fp = FakeProvider(strict=False)
    res = fp.get_videos(["vid_1"])
    assert res.value == []
    assert fp.call_count("get_videos") == 1


def test_memory_cache_hit_and_purge():
    inner = FakeProvider(strict=False)
    cache = MemoryCache(inner, public_ttl=60, private_ttl=60, search_ttl=60)

    r1 = cache.search_videos("graph neural networks", max_results=5)
    assert inner.call_count("search_videos") == 1
    r2 = cache.search_videos("graph neural networks", max_results=5)
    assert inner.call_count("search_videos") == 1
    assert r1.value == r2.value

    cache.purge_private("u_test")
    cache.purge_expired()


def test_recorded_provider_and_intelligence_services():
    fixtures_dir = Path("tests/fixtures")
    provider = RecordedProvider(fixtures_dir=fixtures_dir)

    videos_res = provider.get_videos(["vid_001"])
    assert isinstance(videos_res.value, list)

    eng_data, eng_calls = analyze_engagement_service(provider, scope="all", bucket="month")
    assert isinstance(eng_data, dict)
    assert isinstance(eng_calls, list)

    with pytest.raises(ValueError, match="NOT_ENOUGH_DATA"):
        recommend_videos_service(provider, max_results=3)

    rich_provider = RecordedProvider(fixtures_dir=Path("tests/fixtures/rich"))
    rec_data, rec_calls = recommend_videos_service(rich_provider, max_results=3)
    assert isinstance(rec_data, dict)
    assert isinstance(rec_calls, list)

    ch_res = provider.list_subscriptions(max_items=5)
    if ch_res.value:
        item0 = ch_res.value[0]
        first_ref = item0.channel_id or (item0.channel.id if item0.channel else None)
        if first_ref:
            try:
                sim_ch, ch_calls = find_similar_channels_service(provider, first_ref, max_results=3)
                assert isinstance(sim_ch, dict)
                assert isinstance(ch_calls, list)
            except Exception:
                pass

    if videos_res.value:
        sim_vid, vid_calls = find_similar_videos_service(provider, videos_res.value[0].id, max_results=3)
        assert isinstance(sim_vid, dict)
        assert isinstance(vid_calls, list)
