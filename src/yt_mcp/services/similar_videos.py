"""Similar videos service conforming to SPEC-L5-02."""

from __future__ import annotations

from collections import Counter
from typing import Any, Sequence
from yt_mcp.config import get_config
from yt_mcp.models.video import Video
from yt_mcp.core.identifiers import parse_video_ref
from yt_mcp.core.text import build_video_document, build_queries, topic_tokens, video_anchors
from yt_mcp.core.similarity import compute_tfidf_vectors, cosine_similarity, score_video_similarity
from yt_mcp.providers.base import Provider, CallRecord


def find_similar_videos_service(
    provider: Provider,
    video_ref: str,
    max_results: int = 10,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Execute find_similar_videos workflow (SPEC-L5-02)."""
    cfg = get_config()
    if type(max_results) is not int or not 1 <= max_results <= min(25, cfg.results.max):
        raise ValueError("INVALID_INPUT: 'max_results' must be an integer between 1 and the configured maximum (at most 25).")
    all_calls: list[CallRecord] = []

    # 1. Parse reference
    seed_id = parse_video_ref(video_ref)

    # 2. videos.list for seed
    seed_res = provider.get_videos([seed_id])
    all_calls.extend(seed_res.calls)
    if not seed_res.value:
        raise ValueError(f"NOT_FOUND_OR_PRIVATE: Seed video '{seed_id}' was not found or is private.")

    seed_video = seed_res.value[0]

    # 3. Channel uploads playlist
    uploads_pl = f"UU{seed_video.channel_id[2:]}" if len(seed_video.channel_id) > 2 else ""
    candidate_ids: set[str] = set()
    search_ids: dict[str, None] = {}

    # 4. playlistItems.list on uploads playlist
    if uploads_pl:
        try:
            pl_res = provider.list_playlist_items(uploads_pl, max_items=50)
            all_calls.extend(pl_res.calls)
            for item in pl_res.value:
                if item.video_id != seed_id:
                    candidate_ids.add(item.video_id)
        except (RuntimeError, ValueError) as exc:
            if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                raise

    # 5. Up to similarity.max_searches calls with queries from build_queries
    queries = build_queries(seed_video.title, seed_video.tags, max_queries=cfg.similarity.max_searches)
    if not queries:
        queries = build_queries(" ".join(sorted(video_anchors(seed_video.title, seed_video.tags, seed_video.description)))[:100], (), max_queries=cfg.similarity.max_searches)
    for q in queries:
        try:
            s_res = provider.search_videos(q, max_results=25, language=seed_video.language)
            all_calls.extend(s_res.calls)
            for vid in s_res.value:
                if vid != seed_id:
                    candidate_ids.add(vid)
                    search_ids.setdefault(vid, None)
        except (RuntimeError, ValueError) as exc:
            if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                raise

    # 6. Deduplicate & cap candidates at similarity.max_candidates
    cand_list = (list(search_ids) + sorted(candidate_ids - search_ids.keys()))[:cfg.similarity.max_candidates]
    total_candidates_considered = len(cand_list)

    # 7. Batch fetch candidate videos
    cand_videos: list[Video] = []
    if cand_list:
        v_res = provider.get_videos(cand_list)
        all_calls.extend(v_res.calls)
        cand_videos = v_res.value

    dropped_count = total_candidates_considered - len(cand_videos)

    # 8. Score and rank
    seed_doc = build_video_document(seed_video.title, seed_video.tags, seed_video.description)
    cand_docs = [build_video_document(c.title, c.tags, c.description) for c in cand_videos]

    all_docs = [seed_doc] + cand_docs
    all_vectors = compute_tfidf_vectors(all_docs)
    seed_vec = all_vectors[0] if all_vectors else {}

    scored_items: list[dict[str, Any]] = []
    weights_dict = {
        "text": cfg.similarity.weights.text,
        "category": cfg.similarity.weights.category,
        "channel": cfg.similarity.weights.channel,
        "duration": cfg.similarity.weights.duration,
        "language": cfg.similarity.weights.language,
    }

    for i, cand in enumerate(cand_videos):
        cand_vec = all_vectors[i + 1] if i + 1 < len(all_vectors) else {}
        s_text = cosine_similarity(seed_vec, cand_vec)

        # Require meaningful title/tag overlap, not description boilerplate.
        anchors = video_anchors(seed_video.title, seed_video.tags, seed_video.description)
        shared = anchors & video_anchors(cand.title, cand.tags, cand.description)
        weak_terms = {"learning", "code", "system"}
        if not shared or (anchors - weak_terms and not shared - weak_terms) or s_text < cfg.similarity.min_text_similarity:
            dropped_count += 1
            continue

        # Extract shared terms
        shared_terms = sorted((t for t in shared if t in seed_vec and t in cand_vec), key=lambda t: (-seed_vec[t] * cand_vec[t], t))

        score, reasons = score_video_similarity(
            seed_id=seed_video.id,
            seed_channel_id=seed_video.channel_id,
            seed_category_id=seed_video.category_id,
            seed_duration=seed_video.duration_seconds,
            seed_language=seed_video.language,
            cand_id=cand.id,
            cand_channel_id=cand.channel_id,
            cand_category_id=cand.category_id,
            cand_duration=cand.duration_seconds,
            cand_language=cand.language,
            s_text=s_text,
            shared_terms=shared_terms,
            weights=weights_dict,
            duration_cap=cfg.similarity.duration_cap,
        )

        scored_items.append({
            "video_id": cand.id,
            "title": str(cand.title),
            "channel": str(cand.channel_title),
            "duration_seconds": cand.duration_seconds,
            "score": score,
            "reasons": reasons,
        })

    # Sort descending by score, ties broken by video ID ascending
    scored_items.sort(key=lambda x: (-x["score"], x["video_id"]))
    results = scored_items[:max_results]

    data = {
        "seed": {
            "id": seed_video.id,
            "title": str(seed_video.title),
        },
        "results": results,
        "candidates_considered": total_candidates_considered,
        "dropped": dropped_count,
        "relevance_basis": "title_and_tags_with_clean_description_fallback",
        "qualified_candidates": len(scored_items),
    }
    return data, all_calls
