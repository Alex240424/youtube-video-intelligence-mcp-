from __future__ import annotations

import threading
import time

import pytest

from youtube_mcp.models import (
    ConstraintReport,
    DomainError,
    ErrorCode,
    PlaylistConstraints,
    Proposal,
    Video,
)
from youtube_mcp.playlist_planner import compute_proposal_hash
from youtube_mcp.proposal_store import ProposalStore


def make_proposal() -> Proposal:
    """Build a valid proposal with a correctly calculated content hash."""

    constraints = PlaylistConstraints(
        topic="Python programming",
        total_minutes=30,
        max_video_minutes=20,
        language="en",
    )

    videos = [
        Video(
            video_id="abcdefghijk",
            title="Python Tutorial",
            channel_id="UC123456789",
            channel_title="Python Academy",
            published_at="2026-01-01T00:00:00Z",
            duration_seconds=1800,
            language="en",
        )
    ]

    total_seconds = 1800
    proposal_id = "prop_legacy_test"

    content_hash = compute_proposal_hash(
        proposal_id,
        [video.video_id for video in videos],
        total_seconds,
        constraints,
    )

    return Proposal(
        proposal_id=proposal_id,
        created_at=time.time(),
        expires_at=time.time() + 900,
        constraints=constraints,
        videos=videos,
        total_seconds=total_seconds,
        constraint_report=ConstraintReport(
            max_video_ok=True,
            total_within_tolerance=True,
            language_ok=True,
            target_seconds=1800,
            achieved_seconds=1800,
        ),
        content_hash=content_hash,
    )


def make_store():
    store = ProposalStore()
    proposal = make_proposal()
    store.store_proposal(proposal)
    return store, proposal


def test_claim_write_blocks_duplicate_claims():
    store, proposal = make_store()

    claimed = store.claim_write(proposal.proposal_id, True)

    assert claimed.proposal_id == proposal.proposal_id

    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, True)


def test_release_write_allows_safe_retry():
    store, proposal = make_store()

    store.claim_write(proposal.proposal_id, True)
    store.release_write(proposal.proposal_id)

    # A new claim is allowed because no external write was attempted.
    claimed = store.claim_write(proposal.proposal_id, True)

    assert claimed.proposal_id == proposal.proposal_id


def test_record_playlist_created_retains_claim_until_completion():
    store, proposal = make_store()

    store.claim_write(proposal.proposal_id, True)

    store.record_playlist_created(
        proposal.proposal_id,
        "youtube_playlist_123",
    )

    stored = store.get_and_validate(
        proposal.proposal_id,
        confirmed=True,
    )

    assert stored.playlist_id == "youtube_playlist_123"
    assert stored.status == "proposed"
    assert stored.playlist_creation_unknown is False

    # The claim must remain active while video insertion is in progress.
    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, True)


def test_mark_created_completes_lifecycle_and_blocks_replay():
    store, proposal = make_store()

    store.claim_write(proposal.proposal_id, True)

    store.record_playlist_created(
        proposal.proposal_id,
        "youtube_playlist_123",
    )

    store.mark_created(proposal.proposal_id)

    stored = store.get_and_validate(
        proposal.proposal_id,
        confirmed=True,
        allow_created=True,
    )

    assert stored.status == "created"
    assert stored.playlist_id == "youtube_playlist_123"

    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, True)


def test_mark_partially_created_blocks_replay():
    store, proposal = make_store()

    store.claim_write(proposal.proposal_id, True)

    store.record_playlist_created(
        proposal.proposal_id,
        "youtube_playlist_123",
    )

    store.mark_partially_created(proposal.proposal_id)

    stored = store.get_and_validate(
        proposal.proposal_id,
        confirmed=True,
        allow_created=True,
    )

    assert stored.status == "partially_created"

    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, True)


def test_uncertain_playlist_creation_blocks_replay():
    store, proposal = make_store()

    store.claim_write(proposal.proposal_id, True)

    store.mark_playlist_creation_unknown(proposal.proposal_id)

    stored = store.get_and_validate(
        proposal.proposal_id,
        confirmed=True,
        allow_created=True,
    )

    assert stored.status == "partially_created"
    assert stored.playlist_creation_unknown is True

    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, True)


def test_concurrent_claim_allows_only_one_writer():
    store, proposal = make_store()

    barrier = threading.Barrier(2)
    successful_claims = []
    rejected_claims = []

    def worker():
        barrier.wait()

        try:
            store.claim_write(proposal.proposal_id, True)
            successful_claims.append(True)
        except DomainError:
            rejected_claims.append(True)

    threads = [
        threading.Thread(target=worker),
        threading.Thread(target=worker),
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join(timeout=5)

    assert all(not thread.is_alive() for thread in threads)
    assert len(successful_claims) == 1
    assert len(rejected_claims) == 1


def test_explicit_confirmation_is_required():
    store, proposal = make_store()

    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, False)

    with pytest.raises(DomainError):
        store.claim_write(proposal.proposal_id, "true")
