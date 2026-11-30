"""Unit tests for Proposal Store and two-step confirmation (Task T-23, FR-5.7..5.9, ADR-009, TQ-4)."""

import time
import unittest
from youtube_mcp.models import DomainError, ErrorCode, PlaylistConstraints, Video
from youtube_mcp.playlist_planner import build_playlist_proposal
from youtube_mcp.proposal_store import ProposalStore


class TestProposalStore(unittest.TestCase):
    """Test suite for proposal caching, expiration, hash validation, and confirmation."""

    def setUp(self):
        self.store = ProposalStore()
        vid = Video(
            video_id="vid_test1111",
            title="Linear Algebra Lecture",
            channel_id="UC_math",
            channel_title="Math",
            published_at="2024-01-01T00:00:00Z",
            duration_seconds=900,
        )
        constraints = PlaylistConstraints(
            topic="Linear Algebra",
            total_minutes=15,
            max_video_minutes=15,
            language="en",
        )
        self.proposal = build_playlist_proposal([vid], constraints, ttl_seconds=10)

    def test_store_and_validate_success(self):
        self.store.store_proposal(self.proposal)
        validated = self.store.get_and_validate(self.proposal.proposal_id, confirmed=True)
        self.assertEqual(validated.proposal_id, self.proposal.proposal_id)

    def test_unconfirmed_proposal_rejected(self):
        self.store.store_proposal(self.proposal)
        with self.assertRaises(DomainError) as ctx:
            self.store.get_and_validate(self.proposal.proposal_id, confirmed=False)
        self.assertEqual(ctx.exception.code, ErrorCode.PROPOSAL_INVALID.value)

    def test_unknown_proposal_id_rejected(self):
        with self.assertRaises(DomainError) as ctx:
            self.store.get_and_validate("prop_nonexistent", confirmed=True)
        self.assertEqual(ctx.exception.code, ErrorCode.PROPOSAL_INVALID.value)

    def test_expired_proposal_rejected(self):
        expired_proposal = self.proposal.model_copy()
        expired_proposal.expires_at = time.time() - 10  # Expired in past
        self.store.store_proposal(expired_proposal)

        with self.assertRaises(DomainError) as ctx:
            self.store.get_and_validate(expired_proposal.proposal_id, confirmed=True)
        self.assertEqual(ctx.exception.code, ErrorCode.PROPOSAL_INVALID.value)
        self.assertIn("expired", ctx.exception.message.lower())

    def test_already_created_proposal_cannot_be_reused(self):
        self.store.store_proposal(self.proposal)
        self.store.mark_created(self.proposal.proposal_id)

        with self.assertRaises(DomainError) as ctx:
            self.store.get_and_validate(self.proposal.proposal_id, confirmed=True)
        self.assertEqual(ctx.exception.code, ErrorCode.PROPOSAL_INVALID.value)
        self.assertIn("already", ctx.exception.message.lower())


if __name__ == "__main__":
    unittest.main()
