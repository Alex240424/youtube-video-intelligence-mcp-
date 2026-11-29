"""Playlist analysis service conforming to SPEC-L5-07 and SK-1.6."""

from __future__ import annotations

from collections import Counter
import statistics
from typing import Any, Optional
from yt_mcp.models.proposal import thaw, write_receipt
from yt_mcp.providers.base import CallRecord, Provider
from yt_mcp.services.persistent_proposals import get_proposal_store
from yt_mcp.services.proposal_store import ProposalStore


def analyze_playlist_service(
    provider: Provider,
    proposal_store: ProposalStore,
    proposal_id: Optional[str] = None,
    playlist_id: Optional[str] = None,
    user_ns: str = "anon",
    default_store: ProposalStore | None = None,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Analyze a playlist or proposal structure (SPEC-L5-07)."""
    proposal_store = proposal_store or default_store or get_proposal_store()
    if not isinstance(user_ns, str) or not user_ns.strip():
        raise ValueError("INVALID_INPUT: user_ns must be a non-empty string.")
    if proposal_id is not None and (not isinstance(proposal_id, str) or not proposal_id.strip()):
        raise ValueError("INVALID_INPUT: proposal_id must be a non-empty string when provided.")
    if playlist_id is not None and (not isinstance(playlist_id, str) or not playlist_id.strip()):
        raise ValueError("INVALID_INPUT: playlist_id must be a non-empty string when provided.")

    all_calls: list[CallRecord] = []
    items: list[dict[str, Any]] = []
    truncated = False
    receipt: dict[str, Any] = {}

    if proposal_id:
        p = proposal_store.get(proposal_id, user_ns)
        if not p:
            raise ValueError(f"PROPOSAL_INVALID: Proposal '{proposal_id}' was not found.")
        if p.status in ("created", "partially_created"):
            receipt = {"write_receipt": write_receipt(p)}
        videos = thaw(p.videos)
        created_set = set(thaw(p.created_items))
        items = [v for v in videos if p.status not in ("created", "partially_created") or v["id"] in created_set]
    elif playlist_id:
        pl_items_res = provider.list_playlist_items(playlist_id, max_items=100)
        all_calls.extend(pl_items_res.calls)
        truncated = pl_items_res.truncated
        vids = [it.video_id for it in pl_items_res.value]
        if vids:
            v_res = provider.get_videos(vids)
            all_calls.extend(v_res.calls)
            by_id = {v.id: v for v in v_res.value}
            for entry in pl_items_res.value:
                v = by_id.get(entry.video_id)
                items.append({
                    "id": entry.video_id,
                    "title": str(v.title if v else entry.title),
                    "channel_id": v.channel_id if v else None,
                    "channel_title": str(v.channel_title) if v else None,
                    "duration_seconds": v.duration_seconds if v else None,
                    "language": v.language if v else None,
                    "unavailable": v is None,
                })
    else:
        raise ValueError("INVALID_INPUT: Either 'proposal_id' or 'playlist_id' must be provided.")

    if not items:
        return {
            **receipt,
            "total_duration_seconds": 0,
            "video_count": 0,
            "channels_represented": 0,
            "channel_distribution": [],
            "duration_spread": {"mean_seconds": None, "median_seconds": None, "min_seconds": None, "max_seconds": None, "iqr_seconds": None},
            "truncated": truncated,
            "unavailable_video_count": 0,
            "unknown_duration_count": 0,
            "languages": [],
        }, all_calls

    durations = [it["duration_seconds"] for it in items if it.get("duration_seconds")]
    unknown_dur_count = len(items) - len(durations)

    ch_counts: Counter[str] = Counter()
    for it in items:
        ch = it.get("channel_title") or it.get("channel_id", "Unknown")
        if ch:
            ch_counts[ch] += 1

    channel_dist = []
    tot_videos = len(items)
    for ch, cnt in ch_counts.most_common():
        channel_dist.append({
            "channel": ch,
            "count": cnt,
            "share": round(cnt / tot_videos, 3),
        })

    langs = sorted(list(set(it.get("language") for it in items if it.get("language"))))

    if durations:
        durations.sort()
        mean_d = round(statistics.mean(durations), 1)
        med_d = round(statistics.median(durations), 1)
        min_d = min(durations)
        max_d = max(durations)
        q25 = durations[len(durations) // 4]
        q75 = durations[(len(durations) * 3) // 4]
        iqr = q75 - q25
    else:
        mean_d = med_d = min_d = max_d = iqr = None

    return {
        **receipt,
        "total_duration_seconds": sum(durations),
        "video_count": tot_videos,
        "truncated": truncated,
        "channels_represented": len(ch_counts),
        "channel_distribution": channel_dist,
        "duration_spread": {
            "mean_seconds": mean_d,
            "median_seconds": med_d,
            "min_seconds": min_d,
            "max_seconds": max_d,
            "iqr_seconds": iqr,
        },
        "unknown_duration_count": unknown_dur_count,
        "unavailable_video_count": sum(bool(it.get("unavailable")) for it in items),
        "languages": langs,
    }, all_calls
