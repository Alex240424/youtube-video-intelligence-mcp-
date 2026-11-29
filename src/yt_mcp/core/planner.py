"""Playlist constraint satisfaction and dynamic programming selection pure functions conforming to SPEC-L4-07."""

from __future__ import annotations

import math
from typing import Any, Sequence


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def select_playlist(
    candidates: Sequence[dict[str, Any]],
    total_seconds: int,
    max_video_seconds: int,
    language: str | None = None,
    unknown_language_policy: str = "exclude",
    tolerance: float = 0.10,
    max_candidates: int = 60,
    min_video_seconds: int = 1,
    min_relevance: float = 0.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Select a duration-feasible subset by exact-second bounded knapsack."""
    if not _is_strict_int(total_seconds) or total_seconds <= 0:
        raise ValueError("INVALID_INPUT: total_seconds must be a positive integer.")
    if not _is_strict_int(max_video_seconds) or max_video_seconds <= 0:
        raise ValueError("INVALID_INPUT: max_video_seconds must be a positive integer.")
    if not _is_strict_int(min_video_seconds) or min_video_seconds <= 0:
        raise ValueError("INVALID_INPUT: min_video_seconds must be a positive integer.")
    if min_video_seconds > max_video_seconds:
        raise ValueError("INVALID_INPUT: Minimum video duration exceeds maximum; choose an explicit lower minimum.")
    if not _is_strict_int(max_candidates) or max_candidates <= 0:
        raise ValueError("INVALID_INPUT: max_candidates must be a positive integer.")
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("INVALID_INPUT: tolerance must be a finite non-negative number.")
    if isinstance(min_relevance, bool) or not isinstance(min_relevance, (int, float)) or not math.isfinite(min_relevance) or min_relevance < 0:
        raise ValueError("INVALID_INPUT: min_relevance must be a finite non-negative number.")
    if unknown_language_policy not in ("exclude", "allow_uncertain", "include_unknown"):
        raise ValueError("INVALID_INPUT: Invalid unknown_language_policy.")

    unknown_duration_count = 0
    excluded_too_long_count = 0
    wrong_language_count = 0
    unknown_language_excluded_count = 0

    filtered: list[dict[str, Any]] = []
    excluded_too_short = excluded_low_relevance = 0

    for item in candidates:
        dur = item.get("duration_seconds")
        if not _is_strict_int(dur) or dur <= 0:
            unknown_duration_count += 1
            continue

        if dur > max_video_seconds:
            excluded_too_long_count += 1
            continue

        if dur < min_video_seconds:
            excluded_too_short += 1
            continue
        if not item.get("topic_match", True) or item.get("score", 0.0) < min_relevance:
            excluded_low_relevance += 1
            continue

        item_lang = item.get("language")
        if language is not None:
            norm_req_lang = language.strip().lower().split("-")[0]
            if not norm_req_lang:
                raise ValueError("INVALID_INPUT: language cannot be blank.")
            if item_lang is None:
                if unknown_language_policy == "exclude":
                    unknown_language_excluded_count += 1
                    continue
                else:
                    item = dict(item)
                    item["language_unknown"] = True
            else:
                norm_item_lang = str(item_lang).strip().lower().split("-")[0]
                if norm_item_lang != norm_req_lang:
                    wrong_language_count += 1
                    continue

        filtered.append(dict(item))

    if not filtered:
        raise ValueError(
            f"CONSTRAINTS_UNSATISFIABLE: No candidates passed constraints "
            f"(unknown duration={unknown_duration_count}, too long={excluded_too_long_count}, "
            f"too short={excluded_too_short}, low topic relevance={excluded_low_relevance}, "
            f"wrong language={wrong_language_count}, unknown language={unknown_language_excluded_count})."
        )

    id_map: dict[str, dict[str, Any]] = {}
    for item in filtered:
        vid = item["id"]
        if vid not in id_map or item.get("score", 0.0) > id_map[vid].get("score", 0.0):
            id_map[vid] = item

    title_channel_map: dict[tuple[str, str], dict[str, Any]] = {}
    for item in id_map.values():
        key = (item.get("channel_id", ""), item.get("title", "").strip().lower())
        if key not in title_channel_map or item.get("score", 0.0) > title_channel_map[key].get("score", 0.0):
            title_channel_map[key] = item

    deduped = list(title_channel_map.values())
    deduped.sort(key=lambda x: (x.get("score", 0.0), x["id"]), reverse=True)
    pool = deduped[:max_candidates]

    lo = math.ceil(total_seconds * (1.0 - tolerance) - 1e-8)
    hi = math.floor(total_seconds * (1.0 + tolerance) + 1e-8)

    dp = {0: (0.0, 0, 0)}
    for idx, cand in enumerate(pool):
        dur = cand["duration_seconds"]
        value = cand.get("score", 0.0) * dur
        for old_time, (old_score, neg_count, mask) in list(dp.items()):
            t = old_time + dur
            if t > hi:
                continue
            state = (old_score + value, neg_count - 1, mask | (1 << idx))
            if t not in dp or state[:2] > dp[t][:2]:
                dp[t] = state

    feasible = [t for t in dp if t and lo <= t <= hi]
    total_met = bool(feasible)
    if feasible:
        best_time = max(
            feasible,
            key=lambda t: (dp[t][0] / t - 0.1 * abs(t - total_seconds) / total_seconds, -abs(t - total_seconds), dp[t][1], -t),
        )
    else:
        nonempty = [t for t in dp if t]
        best_time = max(nonempty, key=lambda t: (-abs(t - total_seconds), dp[t][0] / t, dp[t][1])) if nonempty else 0
    mask = dp[best_time][2]
    selected_indices = [i for i in range(len(pool)) if mask & (1 << i)]

    selected = [pool[i] for i in selected_indices]
    selected.sort(key=lambda x: (-x.get("score", 0.0), x["id"]))

    achieved_total = sum(v["duration_seconds"] for v in selected)

    report = {
        "topic": {"met": bool(selected), "excluded_low_relevance": excluded_low_relevance, "basis": "metadata_only"},
        "min_video_seconds": {"requested": min_video_seconds, "met": bool(selected), "excluded_too_short": excluded_too_short},
        "max_video_seconds": {
            "requested": max_video_seconds,
            "met": bool(selected),
            "excluded_too_long": excluded_too_long_count,
        },
        "language": {
            "requested": language or "any",
            "met": bool(selected),
            "basis": "metadata_only_primary_language",
            "all_selected_have_matching_metadata": all(not v.get("language_unknown") for v in selected),
            "uncertain_selected": sum(bool(v.get("language_unknown")) for v in selected),
            "wrong_language_excluded": wrong_language_count,
            "unknown_language_excluded": unknown_language_excluded_count,
        },
        "total_seconds": {
            "requested": total_seconds,
            "achieved": achieved_total,
            "tolerance": tolerance,
            "met": total_met,
        },
    }

    return selected, report
