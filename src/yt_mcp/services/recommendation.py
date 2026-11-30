"""Recommendation service conforming to SPEC-L5-04 and CON-2."""

from __future__ import annotations

from collections import Counter
import math
from typing import Any
from yt_mcp.config import get_config
from yt_mcp.models.video import Video
from yt_mcp.core.text import build_video_document, tokenize
from yt_mcp.core.similarity import compute_tfidf_vectors, cosine_similarity
from yt_mcp.providers.base import Provider, CallRecord


def recommend_videos_service(
    provider: Provider,
    max_results: int = 10,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Execute personalized recommendations without watch history (SPEC-L5-04, FR-3)."""
    cfg = get_config()
    if type(max_results) is not int or not 1 <= max_results <= min(25, cfg.results.max):
        raise ValueError("INVALID_INPUT: 'max_results' must be an integer between 1 and the configured maximum (at most 25).")
    all_calls: list[CallRecord] = []

    # 1. Gather user library data
    liked_res = provider.list_liked(max_items=cfg.library.max_likes)
    all_calls.extend(liked_res.calls)
    liked_items = liked_res.value

    subs_res = provider.list_subscriptions(max_items=cfg.library.max_subscriptions)
    all_calls.extend(subs_res.calls)
    sub_items = subs_res.value

    pl_res = provider.list_own_playlists()
    all_calls.extend(pl_res.calls)
    playlists = pl_res.value

    # Extract user videos
    known_videos: dict[str, Video] = {}
    known_ids: set[str] = set()

    for item in liked_items:
        if item.video_id is not None:
            known_ids.add(item.video_id)
        if item.video:
            known_videos[item.video.id] = item.video
            known_ids.add(item.video.id)

    # Only distinct subscriptions with metadata contribute preference evidence.
    known_channels = {item.channel.id: item.channel for item in sub_items if item.channel is not None}

    playlist_count = 0
    playlist_truncated = bool(pl_res.truncated or len(playlists) > cfg.library.max_playlists)
    for playlist in playlists[:cfg.library.max_playlists]:
        entries = provider.list_playlist_items(playlist.id, max_items=cfg.library.max_playlist_items)
        playlist_truncated |= entries.truncated or playlist.item_count > len(entries.value)
        all_calls.extend(entries.calls)
        ids = [entry.video_id for entry in entries.value]
        playlist_count += len(ids)
        known_ids.update(ids)
        if ids:
            result = provider.get_videos(ids)
            all_calls.extend(result.calls)
            known_videos.update({v.id: v for v in result.value})
    # Check minimum threshold
    total_gathered = len(known_videos) + len(known_channels)
    if total_gathered < cfg.recommend.min_items:
        counts = {"likes": len(liked_items), "subscriptions": len(sub_items), "playlist_items": playlist_count, "unique_available_videos": len(known_videos)}
        raise ValueError(
            f"NOT_ENOUGH_DATA: User library contains only {total_gathered} items (minimum {cfg.recommend.min_items} required). Details: {counts}"
        )

    # 2. Build taste profile centroid
    video_docs = [build_video_document(v.title, v.tags, v.description) for v in known_videos.values()]
    video_docs.extend(Counter(tokenize(f"{ch.title} {ch.description}")) for ch in known_channels.values())
    all_vecs = compute_tfidf_vectors(video_docs)

    centroid: dict[str, float] = {}
    if all_vecs:
        for vec in all_vecs:
            for term, val in vec.items():
                centroid[term] = centroid.get(term, 0.0) + val
        for term in centroid:
            centroid[term] /= len(all_vecs)

    # Preferred channels and categories
    ch_counts: Counter[str] = Counter()
    cat_counts: Counter[str] = Counter()
    durations: list[int] = []

    for v in known_videos.values():
        ch_counts[v.channel_id] += 1
        if v.category_id:
            cat_counts[v.category_id] += 1
        if v.duration_seconds and v.duration_seconds > 0:
            durations.append(v.duration_seconds)

    for ch in known_channels.values():
        ch_counts[ch.id] += 1

    # Typical duration range (25th to 75th percentile)
    if durations:
        durations.sort()
        p25 = durations[len(durations) // 4]
        p75 = durations[(len(durations) * 3) // 4]
    else:
        p25, p75 = 300, 1200

    # 3. Candidate discovery
    # Top terms from centroid
    top_terms = [t for t, _ in sorted(centroid.items(), key=lambda x: x[1], reverse=True)[:5]]
    cand_ids: set[str] = set()

    if top_terms:
        q = " ".join(top_terms[:3])
        try:
            s_res = provider.search_videos(q, max_results=25)
            all_calls.extend(s_res.calls)
            for vid in s_res.value:
                if vid not in known_ids:
                    cand_ids.add(vid)
        except (RuntimeError, ValueError) as exc:
            if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                raise

    # Top channels uploads
    top_channels = [ch for ch, _ in ch_counts.most_common(3)]
    for ch_id in top_channels:
        up_pl = f"UU{ch_id[2:]}" if len(ch_id) > 2 else ""
        if up_pl:
            try:
                pl_items = provider.list_playlist_items(up_pl, max_items=10)
                all_calls.extend(pl_items.calls)
                for it in pl_items.value:
                    if it.video_id not in known_ids:
                        cand_ids.add(it.video_id)
            except (RuntimeError, ValueError) as exc:
                if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                    raise

    # 4. Batch fetch candidate videos
    cand_list = sorted(cand_ids)[:50]
    cand_videos: list[Video] = []
    if cand_list:
        v_res = provider.get_videos(cand_list)
        all_calls.extend(v_res.calls)
        cand_videos = [v for v in v_res.value if v.id not in known_ids]

    # 5. Score candidates
    cand_docs = [build_video_document(c.title, c.tags, c.description) for c in cand_videos]
    combined_docs = [Counter({t: int(v * 100) for t, v in centroid.items()})] + cand_docs
    combined_vecs = compute_tfidf_vectors(combined_docs)
    norm_centroid = combined_vecs[0] if combined_vecs else {}

    scored: list[dict[str, Any]] = []
    w_text = cfg.recommend.weights.text
    w_chan = cfg.recommend.weights.channel
    w_cat = cfg.recommend.weights.category
    w_dur = cfg.recommend.weights.duration

    for i, cand in enumerate(cand_videos):
        cand_vec = combined_vecs[i + 1] if i + 1 < len(combined_vecs) else {}
        s_text = cosine_similarity(norm_centroid, cand_vec)

        # Signal calculations
        s_chan = 1.0 if cand.channel_id in ch_counts else 0.0
        s_cat = 1.0 if cand.category_id in cat_counts else 0.0

        dur = cand.duration_seconds or 0
        s_dur = (1.0 if p25 <= dur <= p75 else (0.5 if abs(dur - (p25 + p75) / 2) < 600 else 0.0)) if dur > 0 else 0.0

        score = w_text * s_text + w_chan * s_chan + w_cat * s_cat + w_dur * s_dur

        reasons = []
        if s_text > 0.0:
            shared = [t for t in norm_centroid if t in cand_vec and len(t) > 2][:3]
            reasons.append({"signal": "text", "contribution": round(w_text * s_text, 6), "shared_terms": shared})
        if s_chan > 0:
            reasons.append({"signal": "preferred_creator", "contribution": round(w_chan, 3)})
        if s_cat > 0:
            reasons.append({"signal": "preferred_category", "contribution": round(w_cat, 3)})
        if s_dur > 0:
            reasons.append({"signal": "preferred_duration_range", "contribution": round(w_dur * s_dur, 6)})

        scored.append({
            "video_id": cand.id,
            "title": str(cand.title),
            "channel": str(cand.channel_title),
            "duration_seconds": cand.duration_seconds,
            "score": round(score, 4),
            "reasons": reasons,
        })

    scored.sort(key=lambda x: (x["score"], x["video_id"]), reverse=True)
    results = scored[:max_results]

    data = {
        "results": results,
        "basis": {
            "likes": len(liked_items),
            "subscriptions": len(sub_items),
            "playlist_items": playlist_count,
        },
        "watch_history_used": False,
        "coverage": {"limits": cfg.library.model_dump(), "likes_truncated": liked_res.truncated, "subscriptions_truncated": subs_res.truncated, "playlists_truncated": playlist_truncated, "distinct_preference_items": total_gathered},
    }
    return data, all_calls
