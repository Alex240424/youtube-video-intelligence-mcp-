"""Engagement analytics and statistics pure functions conforming to SPEC-L4-08."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import statistics
from typing import Any, Dict, List, Sequence
from yt_mcp.models.user_item import UserItem


def compute_engagement_summary(
    items: Sequence[UserItem],
    scope: str,
    bucket: str,
    now: datetime,
    top_n: int = 10,
    duration_buckets_minutes: Sequence[int] = (4, 10, 20, 40, 60),
) -> dict[str, Any]:
    """Calculate engagement summary statistics over user items (SPEC-L4-08)."""
    total_items = len(items)
    if total_items == 0:
        return {
            "scope": scope,
            "bucket": bucket,
            "total_items": 0,
            "top_channels": [],
            "top_categories": [],
            "channel_distribution": [],
            "category_distribution": [],
            "entry_counts": {"video_entries": 0, "subscription_entries": 0, "known_video_durations": 0, "available_videos_missing_category": 0, "known_channel_entries": 0, "categorized_video_entries": 0},
            "trend": [],
            "duration": {
                "mean_seconds": None,
                "median_seconds": None,
                "min_seconds": None,
                "max_seconds": None,
                "histogram": {},
                "unknown_count": 0,
            },
            "unavailable": {"missing_channel": 0, "missing_category": 0, "unavailable_videos": 0, "missing_timestamp": 0, "category_not_applicable_or_unavailable": 0},
            "highlights": ["No activity recorded for this period."],
        }

    channel_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    missing_channel_count = 0
    missing_cat_count = 0
    unavailable_video_count = 0
    durations: list[int] = []
    unknown_dur_count = 0
    date_buckets: Counter[str] = Counter()
    missing_timestamp_count = 0

    for item in items:
        # Check channel
        ch_title = None
        if item.channel:
            ch_title = str(item.channel.title)
        elif item.video:
            ch_title = str(item.video.channel_title)
        
        if ch_title:
            channel_counts[ch_title] += 1
        else:
            missing_channel_count += 1

        # Check category
        cat = None
        if item.video and item.video.category_id:
            cat = str(item.video.category_id)
        if cat:
            category_counts[cat] += 1
        elif item.video is not None:
            missing_cat_count += 1

        # Check video availability & duration
        if item.kind in ("liked", "playlist_item"):
            if item.video is None:
                unavailable_video_count += 1
            else:
                dur = item.video.duration_seconds
                if dur is not None and dur > 0:
                    durations.append(dur)
                else:
                    unknown_dur_count += 1

        # Trend date bucket
        ts = item.added_at
        if ts is None:
            missing_timestamp_count += 1
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        
        if bucket == "week":
            iso_year, iso_week, _ = ts.isocalendar()
            b_key = f"{iso_year}-W{iso_week:02d}"
        elif bucket == "year":
            b_key = f"{ts.year}"
        else:  # month (default)
            b_key = f"{ts.year}-{ts.month:02d}"

        date_buckets[b_key] += 1

    # Channel shares
    total_known_channels = sum(channel_counts.values())
    top_channels = []
    for ch, cnt in channel_counts.most_common():
        share = cnt / total_known_channels if total_known_channels > 0 else 0.0
        top_channels.append({
            "name": ch,
            "count": cnt,
            "share": round(share, 3),
        })

    # Category shares
    total_known_cats = sum(category_counts.values())
    top_categories = []
    for cat, cnt in category_counts.most_common():
        share = cnt / total_known_cats if total_known_cats > 0 else 0.0
        top_categories.append({
            "category_id": cat,
            "count": cnt,
            "share": round(share, 3),
        })

    # Duration stats & histogram
    hist: dict[str, int] = {}
    limits_sec = [m * 60 for m in duration_buckets_minutes]
    labels = []
    labels.append(f"<{duration_buckets_minutes[0]}min")
    for i in range(len(duration_buckets_minutes) - 1):
        labels.append(f"{duration_buckets_minutes[i]}-{duration_buckets_minutes[i+1]}min")
    labels.append(f">{duration_buckets_minutes[-1]}min")

    for lbl in labels:
        hist[lbl] = 0

    for d in durations:
        placed = False
        if d < limits_sec[0]:
            hist[labels[0]] += 1
            placed = True
        else:
            for i in range(len(limits_sec) - 1):
                if limits_sec[i] <= d < limits_sec[i + 1]:
                    hist[labels[i + 1]] += 1
                    placed = True
                    break
        if not placed and d >= limits_sec[-1]:
            hist[labels[-1]] += 1

    mean_dur = round(statistics.mean(durations), 1) if durations else None
    median_dur = round(statistics.median(durations), 1) if durations else None
    min_dur = min(durations) if durations else None
    max_dur = max(durations) if durations else None

    # Trend list sorted
    sorted_trend = [{"bucket": k, "count": v} for k, v in sorted(date_buckets.items())]

    # Highlights (template strings generated purely from numbers)
    highlights = []
    if top_channels:
        top_c = top_channels[0]
        highlights.append(f"Most represented creator in your library is {top_c['name']} representing {int(top_c['share'] * 100)}% of activity.")
    if mean_dur:
        mean_min = int(round(mean_dur / 60))
        highlights.append(f"Average video duration is approximately {mean_min} minutes.")
    if unavailable_video_count > 0:
        highlights.append(f"{unavailable_video_count} video(s) are no longer available.")

    return {
        "scope": scope,
        "bucket": bucket,
        "total_items": total_items,
        "top_channels": top_channels[:top_n],
        "top_categories": top_categories[:top_n],
        "channel_distribution": top_channels,
        "category_distribution": top_categories,
        "entry_counts": {"video_entries": sum(i.kind in ("liked", "playlist_item") for i in items), "subscription_entries": sum(i.kind == "subscription" for i in items), "known_video_durations": len(durations), "available_videos_missing_category": sum(i.video is not None and not i.video.category_id for i in items), "known_channel_entries": total_known_channels, "categorized_video_entries": total_known_cats},
        "trend": sorted_trend,
        "duration": {
            "mean_seconds": mean_dur,
            "median_seconds": median_dur,
            "min_seconds": min_dur,
            "max_seconds": max_dur,
            "histogram": hist,
            "unknown_count": unknown_dur_count,
        },
        "unavailable": {
            "missing_channel": missing_channel_count,
            "missing_category": missing_cat_count,
            "category_not_applicable_or_unavailable": total_items - total_known_cats - missing_cat_count,
            "missing_timestamp": missing_timestamp_count,
            "unavailable_videos": unavailable_video_count,
        },
        "highlights": highlights,
    }


def compare_engagement_periods(
    a_summary: dict[str, Any],
    b_summary: dict[str, Any],
) -> dict[str, Any]:
    """Compare two engagement summaries and compute percentage point changes (SPEC-L4-08)."""
    a_tot = a_summary.get("total_items", 0)
    b_tot = b_summary.get("total_items", 0)

    if a_tot == 0 or b_tot == 0:
        return {
            "empty": True,
            "item_count_delta": b_tot - a_tot,
            "mean_duration_delta": None,
            "median_duration_delta": None,
            "channel_share_deltas": {},
            "category_share_deltas": {},
            "highlights": ["One or both comparison periods have zero recorded items."],
        }

    # Duration deltas
    a_mean = a_summary.get("duration", {}).get("mean_seconds")
    b_mean = b_summary.get("duration", {}).get("mean_seconds")
    a_med = a_summary.get("duration", {}).get("median_seconds")
    b_med = b_summary.get("duration", {}).get("median_seconds")
    mean_delta = round(b_mean-a_mean,1) if a_mean is not None and b_mean is not None else None
    median_delta = round(b_med-a_med,1) if a_med is not None and b_med is not None else None

    # Channel share deltas
    def exact_shares(summary, distribution, top, key, denominator):
        rows = summary.get(distribution, summary.get(top, []))
        denom = summary.get("entry_counts", {}).get(denominator)
        return {r[key]: r["count"] / denom if denom else r["share"] for r in rows}
    a_ch_shares = exact_shares(a_summary, "channel_distribution", "top_channels", "name", "known_channel_entries")
    b_ch_shares = exact_shares(b_summary, "channel_distribution", "top_channels", "name", "known_channel_entries")
    all_channels = set(a_ch_shares.keys()) | set(b_ch_shares.keys())
    ch_deltas = {}
    for ch in sorted(all_channels):
        diff_pp = round((b_ch_shares.get(ch, 0.0) - a_ch_shares.get(ch, 0.0)) * 100.0, 1)
        ch_deltas[ch] = diff_pp

    a_cats = exact_shares(a_summary, "category_distribution", "top_categories", "category_id", "categorized_video_entries")
    b_cats = exact_shares(b_summary, "category_distribution", "top_categories", "category_id", "categorized_video_entries")
    category_deltas = {k: round(100*(b_cats.get(k,0)-a_cats.get(k,0)), 1) for k in sorted(a_cats.keys() | b_cats.keys())}
    highlights = [
        f"Item count shifted by {b_tot - a_tot:+d} items.",
        f"Mean duration shifted by {mean_delta:+g} seconds." if mean_delta is not None else "Duration comparison unavailable for one or both periods.",
    ]

    return {
        "empty": False,
        "item_count_delta": b_tot - a_tot,
        "mean_duration_delta": mean_delta,
        "median_duration_delta": median_delta,
        "channel_share_deltas": ch_deltas,
        "category_share_deltas": category_deltas,
        "highlights": highlights,
    }
