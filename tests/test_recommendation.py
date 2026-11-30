"""Unit tests for Recommendation Service (Task T-15, FR-3, TQ-1, TQ-4)."""

import unittest
from youtube_mcp.models import UserItem, Video, DomainError, ErrorCode
from youtube_mcp.recommendation import (
    build_user_taste_profile,
    recommend_videos_from_profile,
    UserTasteProfile,
)


class TestRecommendationService(unittest.TestCase):
    """Test suite for taste profile generation, candidate scoring, and exclusions."""

    def setUp(self):
        # Known liked videos
        self.known_liked_1 = UserItem(
            kind="liked",
            item_id="liked_vid_01",
            title="Introduction to Neural Networks and Deep Learning",
            channel_id="UC_ai_edu",
            category_id="28",
            duration_seconds=900,
            added_at="2024-01-01T00:00:00Z",
        )
        self.known_liked_2 = UserItem(
            kind="liked",
            item_id="liked_vid_02",
            title="Gradient Descent and Backpropagation Explained",
            channel_id="UC_ai_edu",
            category_id="28",
            duration_seconds=1200,
            added_at="2024-01-02T00:00:00Z",
        )

        self.user_items = [self.known_liked_1, self.known_liked_2]

        # Candidate videos
        self.candidate_novel = Video(
            video_id="novel_vid_01",
            title="Convolutional Neural Networks for Computer Vision",
            description="Deep dive into CNN architectures, kernels, and filters.",
            tags=["neural networks", "deep learning", "ai", "vision"],
            category_id="28",
            channel_id="UC_ai_edu",
            channel_title="AI Edu",
            published_at="2024-02-01T00:00:00Z",
            duration_seconds=1100,
            language="en",
        )

        # Candidate that is ALREADY in user's liked videos!
        self.candidate_already_liked = Video(
            video_id="liked_vid_01",  # Same as self.known_liked_1!
            title="Introduction to Neural Networks and Deep Learning",
            description="Neural networks intro.",
            tags=["neural networks"],
            category_id="28",
            channel_id="UC_ai_edu",
            channel_title="AI Edu",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=900,
            language="en",
        )

        # Candidate on unrelated topic
        self.candidate_unrelated = Video(
            video_id="unrelated_01",
            title="Gardening 101: Growing Tomatoes in Containers",
            description="Tips for planting and pruning tomatoes in your home garden.",
            tags=["gardening", "plants", "tomatoes"],
            category_id="26",
            channel_id="UC_garden",
            channel_title="Garden Care",
            published_at="2024-02-02T00:00:00Z",
            duration_seconds=800,
            language="en",
        )

    def test_taste_profile_generation(self):
        profile = build_user_taste_profile(self.user_items)
        self.assertGreater(len(profile.top_terms), 0)
        self.assertIn("neural", profile.top_terms)
        self.assertEqual(profile.preferred_channel_id, "UC_ai_edu")
        self.assertEqual(profile.preferred_category_id, "28")
        self.assertAlmostEqual(profile.average_duration_seconds, 1050.0)

    def test_recommendations_exclude_known_videos(self):
        profile = build_user_taste_profile(self.user_items)
        candidates = [
            self.candidate_novel,
            self.candidate_already_liked,
            self.candidate_unrelated,
        ]

        results = recommend_videos_from_profile(profile, candidates, known_item_ids={"liked_vid_01", "liked_vid_02"})

        result_ids = [r.video_id for r in results]
        # Must exclude the already-liked video!
        self.assertNotIn("liked_vid_01", result_ids)
        self.assertIn("novel_vid_01", result_ids)

        # Novel AI video should rank above unrelated gardening video
        self.assertEqual(results[0].video_id, self.candidate_novel.video_id)
        self.assertGreater(results[0].score, 0.4)
        self.assertTrue(len(results[0].reasons) > 0)

    def test_cold_start_raises_not_enough_data(self):
        # Empty user library
        with self.assertRaises(DomainError) as ctx:
            build_user_taste_profile([])
        self.assertEqual(ctx.exception.code, ErrorCode.NOT_ENOUGH_DATA.value)


if __name__ == "__main__":
    unittest.main()
