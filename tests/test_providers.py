"""Provider contract and implementation tests (Task T-19, T-20, SE-6, IF-7..13, TQ-2, TQ-4)."""

import unittest
from youtube_mcp.models import Video, Channel, UserItem, DomainError, ErrorCode
from youtube_mcp.fake_provider import FakeProvider
from youtube_mcp.recorded_provider import RecordedProvider


class TestProviders(unittest.TestCase):
    """Test suite for provider contracts, batching, and error injection."""

    def test_fake_provider_get_videos_and_batching(self):
        provider = FakeProvider()
        # Seed provider with 55 videos
        for i in range(55):
            vid = Video(
                video_id=f"vid_{i:04d}____",
                title=f"Video {i}",
                channel_id="UC_test",
                channel_title="Test Channel",
                published_at="2024-01-01T00:00:00Z",
                duration_seconds=600,
            )
            provider.add_video(vid)

        # Request all 55 videos
        requested_ids = [f"vid_{i:04d}____" for i in range(55)]
        fetched = provider.get_videos(requested_ids)
        self.assertEqual(len(fetched), 55)

        # Confirm call count tracking
        self.assertGreater(provider.call_count, 0)

    def test_fake_provider_error_injection(self):
        provider = FakeProvider()

        # Inject quotaExceeded
        provider.inject_error("quotaExceeded")
        with self.assertRaises(DomainError) as ctx:
            provider.get_videos(["vid_12345678"])
        self.assertEqual(ctx.exception.code, ErrorCode.QUOTA_EXCEEDED.value)

        # Inject youtubeSignupRequired on playlist creation (CON-5, TQ-4)
        provider.clear_injected_errors()
        provider.inject_error("youtubeSignupRequired")
        with self.assertRaises(DomainError) as ctx:
            provider.create_playlist("My Playlist", "Description")
        self.assertEqual(ctx.exception.code, ErrorCode.YOUTUBE_SIGNUP_REQUIRED.value)
        self.assertIn("YouTube channel", ctx.exception.message)

    def test_fake_provider_not_found(self):
        provider = FakeProvider()
        # Empty provider -> video not found
        with self.assertRaises(DomainError) as ctx:
            provider.get_channel("UC_nonexistent_chan_id12")
        self.assertEqual(ctx.exception.code, ErrorCode.NOT_FOUND_OR_PRIVATE.value)

    def test_recorded_provider_loads_fixtures(self):
        # RecordedProvider uses synthetic fixtures for CI (TQ-5)
        provider = RecordedProvider()
        videos = provider.get_videos(["synth_vid01", "synth_vid02"])
        self.assertEqual(len(videos), 2)
        self.assertEqual(videos[0].video_id, "synth_vid01")

        channel = provider.get_channel("UC_synth_educational")
        self.assertEqual(channel.channel_id, "UC_synth_educational")
        self.assertEqual(channel.title, "Synthetic Education")

        user_likes = provider.list_user_likes(limit=5)
        self.assertTrue(len(user_likes) > 0)


if __name__ == "__main__":
    unittest.main()
