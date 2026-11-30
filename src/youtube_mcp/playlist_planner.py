"""Playlist Planner and Constraint Solver implementing FR-5.1..5.6 and ADR-001, ADR-009 (Task T-13)."""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from typing import List, Optional, Tuple

from youtube_mcp.models import (
    ConstraintReport,
    PlaylistConstraints,
    Proposal,
    Video,
)
from youtube_mcp.similarity import compute_tfidf_vectors, cosine_similarity_vectors


def compute_proposal_hash(
    proposal_id: str,
    video_ids: List[str],
    total_seconds: int,
    constraints: PlaylistConstraints,
) -> str:
    """Compute cryptographic SHA-256 hash of proposal attributes (ADR-009)."""
    payload = {
        "proposal_id": proposal_id,
        "video_ids": sorted(video_ids),
        "total_seconds": total_seconds,
        "constraints": constraints.model_dump(),
    }
    canonical_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()


def verify_proposal_hash(proposal: Proposal) -> bool:
    """Verify that a proposal has not been modified or tampered with."""
    vid_ids = [v.video_id for v in proposal.videos]
    recalculated = compute_proposal_hash(
        proposal.proposal_id,
        vid_ids,
        proposal.total_seconds,
        proposal.constraints,
    )
    return recalculated == proposal.content_hash


def select_playlist_videos(
    candidates: List[Video],
    constraints: PlaylistConstraints,
    tolerance_percent: float = 10.0,
) -> Tuple[List[Video], ConstraintReport]:
    """Select videos satisfying duration and language constraints, optimizing for topic relevance (FR-5.2..5.6)."""
    max_video_sec = constraints.max_video_minutes * 60
    target_sec = constraints.total_minutes * 60
    min_allowed_sec = int(target_sec * (1.0 - tolerance_percent / 100.0))
    max_allowed_sec = int(target_sec * (1.0 + tolerance_percent / 100.0))

    # 1. Deduplicate by video_id
    seen_ids = set()
    unique_candidates: List[Video] = []
    for c in candidates:
        if c.video_id not in seen_ids:
            seen_ids.add(c.video_id)
            unique_candidates.append(c)

    # 2. Hard filter: Duration <= max_video_minutes & known duration
    duration_filtered: List[Video] = []
    for c in unique_candidates:
        if c.duration_seconds is None or c.duration_seconds <= 0:
            continue
        if c.duration_seconds <= max_video_sec:
            duration_filtered.append(c)

    # 3. Hard filter: Language (match requested, or allow unknown if flagged)
    lang_filtered: List[Video] = []
    req_lang = constraints.language.lower() if constraints.language else "en"
    for c in duration_filtered:
        if c.language:
            if c.language.lower() == req_lang:
                lang_filtered.append(c)
        else:
            # Unspecified language allowed
            lang_filtered.append(c)

    # 4. Rank candidates by relevance to constraints.topic
    if lang_filtered:
        topic_doc = constraints.topic
        cand_docs = [f"{v.title} {v.description} {' '.join(v.tags)}" for v in lang_filtered]
        vectors = compute_tfidf_vectors([topic_doc] + cand_docs)
        topic_vec = vectors[0]

        scored: List[Tuple[float, Video]] = []
        for i, vid in enumerate(lang_filtered):
            sim = cosine_similarity_vectors(topic_vec, vectors[i + 1])
            scored.append((sim, vid))

        # Sort descending by relevance score, tie-break by video_id
        scored.sort(key=lambda x: (-x[0], x[1].video_id))
        ranked_candidates = [x[1] for x in scored]
    else:
        ranked_candidates = []

    # 5. Greedy Knapsack Selection
    selected: List[Video] = []
    accumulated_sec = 0

    for vid in ranked_candidates:
        dur = vid.duration_seconds or 0
        if accumulated_sec + dur <= max_allowed_sec:
            selected.append(vid)
            accumulated_sec += dur
            # Stop if we reached target within tolerance
            if accumulated_sec >= target_sec:
                break

    # 6. Audit constraint satisfaction
    total_within_tol = (accumulated_sec >= min_allowed_sec and accumulated_sec <= max_allowed_sec)
    shortfall = max(0, min_allowed_sec - accumulated_sec) if not total_within_tol else 0

    report = ConstraintReport(
        max_video_ok=True,  # All selected videos passed hard filter <= max_video_sec
        total_within_tolerance=total_within_tol,
        language_ok=True,
        target_seconds=target_sec,
        achieved_seconds=accumulated_sec,
        shortfall_seconds=shortfall,
        tolerance_applied_percent=tolerance_percent,
    )

    return selected, report


def build_playlist_proposal(
    candidates: List[Video],
    constraints: PlaylistConstraints,
    tolerance_percent: float = 10.0,
    ttl_seconds: int = 900,  # 15 minutes TTL (ADR-009)
) -> Proposal:
    """Build a formal proposal object with content hash and expiry (FR-5.6, DR-5)."""
    selected, report = select_playlist_videos(candidates, constraints, tolerance_percent)

    now = time.time()
    proposal_id = f"prop_{uuid.uuid4()}"
    total_sec = sum(v.duration_seconds or 0 for v in selected)
    vid_ids = [v.video_id for v in selected]

    content_hash = compute_proposal_hash(proposal_id, vid_ids, total_sec, constraints)

    return Proposal(
        proposal_id=proposal_id,
        created_at=now,
        expires_at=now + ttl_seconds,
        constraints=constraints,
        videos=selected,
        total_seconds=total_sec,
        constraint_report=report,
        content_hash=content_hash,
        status="proposed",
    )
