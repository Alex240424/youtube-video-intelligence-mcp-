"""Unit tests for Playlist Planner and Constraint Solver (Task T-13, FR-5.2..5.6, TQ-1)."""

import unittest
from youtube_mcp.models import Video, PlaylistConstraints
from youtube_mcp.playlist_planner import (
    select_playlist_videos,
    build_playlist_proposal,
    verify_proposal_hash,
)


class TestPlaylistPlanner(unittest.TestCase):
    """Test suite for playlist constraint satisfaction and proposal building."""

    def _make_video(self, vid_id: str, minutes: int, title: str = "Test Video", lang: str = "en") -> Video:
        return Video(
            video_id=vid_id,
            title=title,
            description=f"Description for {title}",
            tags=["math", "education"],
            category_id="27",
            channel_id="UC_chan1",
            channel_title="Channel 1",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=minutes * 60,
            language=lang,
        )

    def test_max_video_length_hard_exclusion(self):
        # Scenario: candidates of 10, 19, 21, 25 minutes; max_video = 20
        c10 = self._make_video("vid_10min___", 10, "10 min video")
        c19 = self._make_video("vid_19min___", 19, "19 min video")
        c21 = self._make_video("vid_21min___", 21, "21 min video")
        c25 = self._make_video("vid_25min___", 25, "25 min video")

        constraints = PlaylistConstraints(
            topic="math",
            total_minutes=60,
            max_video_minutes=20,
            language="en",
        )

        selected, report = select_playlist_videos([c10, c19, c21, c25], constraints)

        selected_ids = [v.video_id for v in selected]
        self.assertNotIn(c21.video_id, selected_ids)
        self.assertNotIn(c25.video_id, selected_ids)
        self.assertIn(c10.video_id, selected_ids)
        self.assertIn(c19.video_id, selected_ids)
        self.assertTrue(report.max_video_ok)

    def test_boundary_video_exactly_at_max_length_allowed(self):
        # Video of exactly 20 minutes with max_video = 20 (ADR-001: inclusive)
        c20 = self._make_video("vid_20min___", 20, "20 min boundary")
        constraints = PlaylistConstraints(
            topic="math",
            total_minutes=20,
            max_video_minutes=20,
            language="en",
        )
        selected, report = select_playlist_videos([c20], constraints)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0].video_id, c20.video_id)
        self.assertTrue(report.max_video_ok)

    def test_total_reached_within_tolerance(self):
        # Target 120 minutes with enough candidates
        candidates = [
            self._make_video(f"vid_chunk_{i}", 15, f"Chunk {i}")
            for i in range(12)  # 12 * 15 = 180 min total available
        ]

        constraints = PlaylistConstraints(
            topic="math",
            total_minutes=120,
            max_video_minutes=20,
            language="en",
        )

        selected, report = select_playlist_videos(candidates, constraints, tolerance_percent=10.0)

        total_secs = sum(v.duration_seconds for v in selected)
        target_secs = 120 * 60  # 7200
        min_allowed = int(target_secs * 0.90)  # 6480
        max_allowed = int(target_secs * 1.10)  # 7920

        self.assertGreaterEqual(total_secs, min_allowed)
        self.assertLessEqual(total_secs, max_allowed)
        self.assertTrue(report.total_within_tolerance)
        self.assertEqual(report.shortfall_seconds, 0)

    def test_not_enough_content_reports_shortfall(self):
        # Target 120 minutes, but only 60 minutes available
        candidates = [
            self._make_video(f"short_vid_{i}", 15, f"Short {i}")
            for i in range(4)  # 4 * 15 = 60 min
        ]

        constraints = PlaylistConstraints(
            topic="math",
            total_minutes=120,
            max_video_minutes=20,
            language="en",
        )

        selected, report = select_playlist_videos(candidates, constraints, tolerance_percent=10.0)

        total_secs = sum(v.duration_seconds for v in selected)
        self.assertEqual(total_secs, 60 * 60)
        self.assertFalse(report.total_within_tolerance)
        self.assertGreater(report.shortfall_seconds, 0)
        self.assertTrue(report.max_video_ok)  # Individual constraint still holds!

    def test_language_filtering(self):
        c_en = self._make_video("vid_english_", 15, "English video", lang="en")
        c_fr = self._make_video("vid_french___", 15, "French video", lang="fr")
        c_unknown = self._make_video("vid_unknown__", 15, "Unknown video", lang=None)

        constraints = PlaylistConstraints(
            topic="math",
            total_minutes=45,
            max_video_minutes=20,
            language="en",
        )

        selected, report = select_playlist_videos([c_en, c_fr, c_unknown], constraints)
        selected_ids = [v.video_id for v in selected]

        self.assertIn(c_en.video_id, selected_ids)
        self.assertNotIn(c_fr.video_id, selected_ids)
        self.assertTrue(report.language_ok)

    def test_duplicate_videos_deduplicated(self):
        c1 = self._make_video("duplicate_11", 10, "Duplicate Video")
        c2 = self._make_video("duplicate_11", 10, "Duplicate Video")  # Same ID!
        c3 = self._make_video("unique_vid11", 10, "Unique Video")

        constraints = PlaylistConstraints(
            topic="math",
            total_minutes=30,
            max_video_minutes=20,
            language="en",
        )

        selected, _ = select_playlist_videos([c1, c2, c3], constraints)
        self.assertEqual(len(selected), 2)
        selected_ids = [v.video_id for v in selected]
        self.assertEqual(len(selected_ids), len(set(selected_ids)))

    def test_build_playlist_proposal_and_content_hash(self):
        candidates = [self._make_video(f"vid_{i}_____", 15, f"V {i}") for i in range(5)]
        constraints = PlaylistConstraints(
            topic="Calculus",
            total_minutes=60,
            max_video_minutes=20,
            language="en",
        )

        proposal = build_playlist_proposal(candidates, constraints)

        self.assertTrue(proposal.proposal_id.startswith("prop_"))
        self.assertEqual(proposal.status, "proposed")
        self.assertTrue(len(proposal.content_hash) > 10)
        self.assertTrue(verify_proposal_hash(proposal))

        # Tampering with video list must invalidate content hash
        tampered_proposal = proposal.model_copy(deep=True)
        tampered_proposal.videos.pop()
        self.assertFalse(verify_proposal_hash(tampered_proposal))


if __name__ == "__main__":
    unittest.main()
