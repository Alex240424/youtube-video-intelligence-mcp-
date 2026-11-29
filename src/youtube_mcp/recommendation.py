"""Recommendation Service implementing FR-3, CON-2, and taste profiling (Task T-15)."""

from __future__ import annotations

import statistics
from collections import Counter
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, Field

from youtube_mcp.models import (
    DomainError,
    ErrorCode,
    SimilarityResult,
    UserItem,
    Video,
)
from youtube_mcp.similarity import rank_similar_videos, tokenize


class UserTasteProfile(BaseModel):
    """Normalized taste profile derived from user library without watch history (FR-3.2, CON-2)."""
    top_terms: List[str]
    preferred_channel_id: Optional[str] = None
    preferred_category_id: Optional[str] = None
    average_duration_seconds: float = 0.0
    centroid_text: str = ""


def build_user_taste_profile(user_items: List[UserItem]) -> UserTasteProfile:
    """Build a taste profile from likes, subscriptions, and playlists (FR-3.2).

    Raises:
        DomainError(NOT_ENOUGH_DATA): If user has no activity (cold start, FR-3.6).
    """
    if not user_items:
        raise DomainError(
            code=ErrorCode.NOT_ENOUGH_DATA,
            message="Not enough user activity found to generate personalized recommendations (cold start).",
            retryable=False,
        )

    # 1. Aggregate text terms
    all_tokens: List[str] = []
    for item in user_items:
        all_tokens.extend(tokenize(item.title))

    token_counter = Counter(all_tokens)
    top_terms = [term for term, _ in token_counter.most_common(15)]
    centroid_text = " ".join([item.title for item in user_items])

    # 2. Preferred channel & category
    chan_counter = Counter([item.channel_id for item in user_items if item.channel_id])
    preferred_chan = chan_counter.most_common(1)[0][0] if chan_counter else None

    cat_counter = Counter([item.category_id for item in user_items if item.category_id])
    preferred_cat = cat_counter.most_common(1)[0][0] if cat_counter else None

    # 3. Average duration
    durations = [item.duration_seconds for item in user_items if item.duration_seconds and item.duration_seconds > 0]
    avg_dur = float(statistics.mean(durations)) if durations else 0.0

    return UserTasteProfile(
        top_terms=top_terms,
        preferred_channel_id=preferred_chan,
        preferred_category_id=preferred_cat,
        average_duration_seconds=avg_dur,
        centroid_text=centroid_text,
    )


def recommend_videos_from_profile(
    profile: UserTasteProfile,
    candidates: List[Video],
    known_item_ids: Optional[Set[str]] = None,
    limit: int = 10,
) -> List[SimilarityResult]:
    """Score candidates against user taste profile, excluding already-known videos (FR-3.3..3.5)."""
    known_ids = known_item_ids or set()

    # Filter out known videos (FR-3.4)
    novel_candidates = [c for c in candidates if c.video_id not in known_ids]
    if not novel_candidates:
        return []

    # Construct synthetic seed representing profile centroid
    seed_video = Video(
        video_id="__taste_profile_centroid__",
        title=" ".join(profile.top_terms[:8]),
        description=profile.centroid_text[:300],
        tags=profile.top_terms[:10],
        category_id=profile.preferred_category_id or "0",
        channel_id=profile.preferred_channel_id or "UC_unknown",
        channel_title="Preferred Channels",
        published_at="2024-01-01T00:00:00Z",
        duration_seconds=int(profile.average_duration_seconds) if profile.average_duration_seconds > 0 else 900,
        language="en",
    )

    ranked = rank_similar_videos(seed_video, novel_candidates)

    # Customize reasons for recommendation context
    for r in ranked:
        updated_reasons = []
        for reason in r.reasons:
            if "same channel" in reason:
                updated_reasons.append("from a creator in your library")
            elif "same category" in reason:
                updated_reasons.append("matches your frequent categories")
            elif "duration proximity" in reason:
                updated_reasons.append("matches your typical video runtime")
            else:
                updated_reasons.append(reason)
        r.reasons = updated_reasons or ["aligned with your taste profile"]

    return ranked[:limit]
