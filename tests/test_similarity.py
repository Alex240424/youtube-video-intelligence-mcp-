"""Unit tests for Similarity Engine (Task T-12, FR-1.4..1.7, FR-2.4, TQ-1)."""

import unittest
from youtube_mcp.models import Video, Channel
from youtube_mcp.similarity import (
    compute_tfidf_cosine_similarity,
    rank_similar_videos,
    rank_similar_channels,
    SimilarityWeights,
)


class TestSimilarityEngine(unittest.TestCase):
    """Test suite for TF-IDF cosine similarity, weighted scoring, and ranking."""

    def setUp(self):
        self.seed_video = Video(
            video_id="seed11chars",
            title="Introduction to Linear Algebra and Vector Spaces",
            description="Comprehensive guide to linear algebra, matrices, eigenvalues and vector spaces.",
            tags=["linear algebra", "matrices", "math", "vectors"],
            category_id="27",
            category_name="Education",
            channel_id="UC_3blue1brown",
            channel_title="3Blue1Brown",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=900,
            language="en",
        )

        self.identical_video = Video(
            video_id="ident11char",
            title="Introduction to Linear Algebra and Vector Spaces",
            description="Comprehensive guide to linear algebra, matrices, eigenvalues and vector spaces.",
            tags=["linear algebra", "matrices", "math", "vectors"],
            category_id="27",
            category_name="Education",
            channel_id="UC_3blue1brown",
            channel_title="3Blue1Brown",
            published_at="2024-01-02T00:00:00Z",
            duration_seconds=900,
            language="en",
        )

        self.disjoint_video = Video(
            video_id="disjt11char",
            title="Baking Chocolate Chip Cookies from Scratch",
            description="Learn how to bake delicious chewy cookies with sugar, flour, butter, and vanilla.",
            tags=["baking", "cookies", "food", "dessert"],
            category_id="26",
            category_name="Howto & Style",
            channel_id="UC_baking101",
            channel_title="Baking101",
            published_at="2024-01-03T00:00:00Z",
            duration_seconds=1800,
            language="fr",
        )

        self.partial_video = Video(
            video_id="partl11char",
            title="Eigenvalues and Eigenvectors Explained",
            description="Deep dive into eigenvalues in linear algebra matrices.",
            tags=["linear algebra", "eigenvalues"],
            category_id="27",
            category_name="Education",
            channel_id="UC_mit_ocw",
            channel_title="MIT OpenCourseWare",
            published_at="2024-01-04T00:00:00Z",
            duration_seconds=1000,
            language="en",
        )

        self.no_tags_video = Video(
            video_id="notag11char",
            title="Advanced Vector Spaces and Linear Transformations",
            description="Exploring vector spaces and bases without any tags.",
            tags=[],
            category_id="27",
            category_name="Education",
            channel_id="UC_khanacad",
            channel_title="Khan Academy",
            published_at="2024-01-05T00:00:00Z",
            duration_seconds=850,
            language="en",
        )

    def test_text_similarity_identical_and_disjoint(self):
        text_a = "linear algebra matrices vector spaces"
        text_b = "linear algebra matrices vector spaces"
        sim_ident = compute_tfidf_cosine_similarity(text_a, text_b)
        self.assertAlmostEqual(sim_ident, 1.0, places=2)

        text_disjoint = "cooking recipes chocolate cakes baking"
        sim_disj = compute_tfidf_cosine_similarity(text_a, text_disjoint)
        self.assertAlmostEqual(sim_disj, 0.0, places=2)

    def test_rank_similar_videos_ordering_and_seed_exclusion(self):
        candidates = [
            self.seed_video,        # Seed itself: MUST be excluded!
            self.disjoint_video,
            self.identical_video,
            self.partial_video,
            self.no_tags_video,
        ]

        results = rank_similar_videos(self.seed_video, candidates)

        # Assert seed is excluded
        result_ids = [r.video_id for r in results]
        self.assertNotIn(self.seed_video.video_id, result_ids)

        # Assert identical is top-ranked
        self.assertEqual(results[0].video_id, self.identical_video.video_id)
        self.assertAlmostEqual(results[0].score, 1.0, places=1)

        # Assert disjoint is lowest-ranked
        self.assertEqual(results[-1].video_id, self.disjoint_video.video_id)
        self.assertLess(results[-1].score, 0.2)

        # Assert descending score order
        scores = [r.score for r in results]
        self.assertEqual(scores, sorted(scores, reverse=True))

        # Assert reasons are present
        for r in results:
            self.assertTrue(len(r.reasons) > 0)

    def test_no_tags_falls_back_cleanly(self):
        seed_no_tags = Video(
            video_id="seednotag11",
            title="Quantum Mechanics Fundamentals",
            description="Wavefunction collapse and Schrodinger equation.",
            tags=[],
            category_id="28",
            channel_id="UC_physics",
            channel_title="Physics",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=600,
        )
        cand = Video(
            video_id="candquantum1",
            title="Schrodinger Wavefunction in Quantum Mechanics",
            description="Tutorial on wavefunctions.",
            tags=[],
            category_id="28",
            channel_id="UC_physics2",
            channel_title="Physics2",
            published_at="2024-01-02T00:00:00Z",
            duration_seconds=620,
        )
        results = rank_similar_videos(seed_no_tags, [cand])
        self.assertEqual(len(results), 1)
        self.assertGreater(results[0].score, 0.5)

    def test_weights_influence_ranking(self):
        # Video with high text similarity but different channel/category vs video with same channel
        cand_high_text = Video(
            video_id="candtext1111",
            title="Introduction to Linear Algebra and Vector Spaces",
            description="Comprehensive guide to linear algebra, matrices, eigenvalues and vector spaces.",
            category_id="99",
            channel_id="UC_diff_chan",
            channel_title="Different Channel",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=3000,
        )
        cand_same_chan = Video(
            video_id="candsamechan",
            title="Calculus Fundamentals",
            description="Derivatives and integrals.",
            category_id="27",
            channel_id="UC_3blue1brown",
            channel_title="3Blue1Brown",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=900,
        )

        # Standard weights (text heavy)
        res_default = rank_similar_videos(self.seed_video, [cand_high_text, cand_same_chan])
        self.assertEqual(res_default[0].video_id, cand_high_text.video_id)

        # Channel-heavy weights
        channel_weights = SimilarityWeights(
            text_weight=0.1,
            channel_weight=0.7,
            category_weight=0.1,
            duration_weight=0.1,
            language_weight=0.0,
        )
        res_chan = rank_similar_videos(self.seed_video, [cand_high_text, cand_same_chan], weights=channel_weights)
        self.assertEqual(res_chan[0].video_id, cand_same_chan.video_id)

    def test_rank_similar_channels(self):
        seed_chan = Channel(
            channel_id="UC_veritasium",
            title="Veritasium",
            description="An element of truth - videos about science, physics, astronomy, and mathematics.",
            handle="veritasium",
            topic_keywords=["science", "physics", "experiments"],
            country="US",
            subscriber_count=15000000,
            video_count=400,
        )

        sim_chan = Channel(
            channel_id="UC_smarter_everyday",
            title="SmarterEveryDay",
            description="Exploring the world using science, physics experiments, and engineering.",
            handle="smartereveryday",
            topic_keywords=["science", "physics", "experiments"],
            country="US",
            subscriber_count=11000000,
            video_count=350,
        )

        disj_chan = Channel(
            channel_id="UC_gordon_ramsay",
            title="Gordon Ramsay",
            description="The official YouTube channel of chef Gordon Ramsay. Cooking, recipes, food reviews.",
            handle="gordonramsay",
            topic_keywords=["cooking", "recipes", "food"],
            country="GB",
            subscriber_count=20000000,
            video_count=1000,
        )

        results = rank_similar_channels(seed_chan, [seed_chan, sim_chan, disj_chan])

        # Seed excluded
        self.assertNotIn(seed_chan.channel_id, [r.channel_id for r in results])
        self.assertEqual(results[0].channel_id, sim_chan.channel_id)
        self.assertEqual(results[-1].channel_id, disj_chan.channel_id)


if __name__ == "__main__":
    unittest.main()
