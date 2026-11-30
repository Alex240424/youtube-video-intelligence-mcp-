"""Engagement Analyzer implementing FR-4, DR-4, and ADR-005 (Task T-14)."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from youtube_mcp.models import UserItem

# Standard YouTube category lookup table
YOUTUBE_CATEGORIES: Dict[str, str] = {
    "1": "Film & Animation",
    "2": "Autos & Vehicles",
    "10": "Music",
    "15": "Pets & Animals",
    "17": "Sports",
    "19": "Travel & Events",
    "20": "Gaming",
    "22": "People & Blogs",
    "23": "Comedy",
    "24": "Entertainment",
    "25": "News & Politics",
    "26": "Howto & Style",
    "27": "Education",
    "28": "Science & Technology",
    "29": "Nonprofits & Activism",
}


class EngagementAnalysis(BaseModel):
    """Structured engagement analysis output (FR-4.7)."""
    total_items: int
    top_channels: List[Dict[str, Any]]
    top_categories: List[Dict[str, Any]]
    trends: List[Dict[str, Any]]
    duration_stats: Dict[str, Any]
    summary_text: str = ""


class PeriodComparison(BaseModel):
    """Comparison deltas between two engagement periods (FR-4.5)."""
    period_a_items: int
    period_b_items: int
    channel_deltas: List[Dict[str, Any]]
    category_deltas: List[Dict[str, Any]]
    duration_delta: Dict[str, Any]
    summary_text: str = ""


def _extract_time_bucket(iso_timestamp: str, granularity: str = "monthly") -> str:
    """Parse timestamp into time bucket (e.g. YYYY-MM or YYYY-Www)."""
    try:
        # Normalize trailing Z
        ts = iso_timestamp.replace("Z", "+00:00")
        dt = datetime.fromisoformat(ts)
        if granularity == "weekly":
            year, week, _ = dt.isocalendar()
            return f"{year}-W{week:02d}"
        else:
            return dt.strftime("%Y-%m")
    except Exception:
        return "Unknown"


def analyze_user_engagement(
    items: List[UserItem],
    granularity: Literal["monthly", "weekly"] = "monthly",
) -> EngagementAnalysis:
    """Analyze engagement metrics across channels, categories, trends, and durations (FR-4)."""
    total = len(items)
    if total == 0:
        return EngagementAnalysis(
            total_items=0,
            top_channels=[],
            top_categories=[],
            trends=[],
            duration_stats={
                "mean_seconds": 0.0,
                "median_seconds": 0.0,
                "min_seconds": 0,
                "max_seconds": 0,
                "distribution": {
                    "under_5m": 0,
                    "5m_to_15m": 0,
                    "15m_to_30m": 0,
                    "over_30m": 0,
                },
            },
            summary_text="No items found for the given scope.",
        )

    # 1. Channel Aggregations
    chan_counter: Counter[str] = Counter()
    for item in items:
        if item.channel_id:
            chan_counter[item.channel_id] += 1

    top_channels = [
        {
            "channel_id": cid,
            "count": cnt,
            "share": round(cnt / total, 4),
        }
        for cid, cnt in chan_counter.most_common(10)
    ]

    # 2. Category Aggregations
    cat_counter: Counter[str] = Counter()
    for item in items:
        cat_id = item.category_id or "0"
        cat_counter[cat_id] += 1

    top_categories = [
        {
            "category_id": cat_id,
            "category_name": YOUTUBE_CATEGORIES.get(cat_id, f"Category {cat_id}"),
            "count": cnt,
            "share": round(cnt / total, 4),
        }
        for cat_id, cnt in cat_counter.most_common(10)
    ]

    # 3. Trends over Time
    bucket_counter: Counter[str] = Counter()
    for item in items:
        if item.added_at:
            bucket = _extract_time_bucket(item.added_at, granularity)
            bucket_counter[bucket] += 1

    sorted_buckets = sorted(bucket_counter.items(), key=lambda x: x[0])
    trends = [{"bucket": b, "count": c} for b, c in sorted_buckets if b != "Unknown"]

    # 4. Duration Preferences
    durations = [item.duration_seconds for item in items if item.duration_seconds and item.duration_seconds > 0]
    if durations:
        mean_dur = round(statistics.mean(durations), 1)
        median_dur = round(float(statistics.median(durations)), 1)
        min_dur = min(durations)
        max_dur = max(durations)

        dist = {
            "under_5m": sum(1 for d in durations if d <= 300),
            "5m_to_15m": sum(1 for d in durations if 300 < d <= 900),
            "15m_to_30m": sum(1 for d in durations if 900 < d <= 1800),
            "over_30m": sum(1 for d in durations if d > 1800),
        }
    else:
        mean_dur = 0.0
        median_dur = 0.0
        min_dur = 0
        max_dur = 0
        dist = {"under_5m": 0, "5m_to_15m": 0, "15m_to_30m": 0, "over_30m": 0}

    duration_stats = {
        "mean_seconds": mean_dur,
        "median_seconds": median_dur,
        "min_seconds": min_dur,
        "max_seconds": max_dur,
        "distribution": dist,
    }

    # Structured narrative summary
    top_cat_name = top_categories[0]["category_name"] if top_categories else "Various"
    summary_text = (
        f"Analyzed {total} items. Top category is '{top_cat_name}' ({top_categories[0]['share']*100:.1f}%). "
        f"Average video duration is {mean_dur/60:.1f} minutes (median {median_dur/60:.1f}m)."
    ) if top_categories else f"Analyzed {total} items."

    return EngagementAnalysis(
        total_items=total,
        top_channels=top_channels,
        top_categories=top_categories,
        trends=trends,
        duration_stats=duration_stats,
        summary_text=summary_text,
    )


def compare_engagement_periods(
    items_a: List[UserItem],
    items_b: List[UserItem],
) -> PeriodComparison:
    """Compare two activity periods and compute deltas in channel shares, categories, and durations (FR-4.5)."""
    analysis_a = analyze_user_engagement(items_a)
    analysis_b = analyze_user_engagement(items_b)

    # Channel deltas
    shares_a = {c["channel_id"]: c["share"] for c in analysis_a.top_channels}
    shares_b = {c["channel_id"]: c["share"] for c in analysis_b.top_channels}
    all_chans = set(shares_a.keys()).union(set(shares_b.keys()))

    channel_deltas: List[Dict[str, Any]] = []
    for cid in all_chans:
        s_a = shares_a.get(cid, 0.0)
        s_b = shares_b.get(cid, 0.0)
        channel_deltas.append({
            "channel_id": cid,
            "period_a_share": s_a,
            "period_b_share": s_b,
            "delta_share": round(s_b - s_a, 4),
        })
    channel_deltas.sort(key=lambda x: -abs(x["delta_share"]))

    # Category deltas
    cat_a = {c["category_id"]: (c["share"], c["category_name"]) for c in analysis_a.top_categories}
    cat_b = {c["category_id"]: (c["share"], c["category_name"]) for c in analysis_b.top_categories}
    all_cats = set(cat_a.keys()).union(set(cat_b.keys()))

    category_deltas: List[Dict[str, Any]] = []
    for cat_id in all_cats:
        s_a = cat_a[cat_id][0] if cat_id in cat_a else 0.0
        s_b = cat_b[cat_id][0] if cat_id in cat_b else 0.0
        cat_name = cat_b[cat_id][1] if cat_id in cat_b else cat_a[cat_id][1]
        category_deltas.append({
            "category_id": cat_id,
            "category_name": cat_name,
            "period_a_share": s_a,
            "period_b_share": s_b,
            "delta_share": round(s_b - s_a, 4),
        })
    category_deltas.sort(key=lambda x: -abs(x["delta_share"]))

    # Duration deltas
    dur_a = analysis_a.duration_stats["mean_seconds"]
    dur_b = analysis_b.duration_stats["mean_seconds"]
    duration_delta = {
        "period_a_mean_seconds": dur_a,
        "period_b_mean_seconds": dur_b,
        "mean_seconds": round(dur_b - dur_a, 2),
    }

    summary_text = (
        f"Compared Period A ({len(items_a)} items) with Period B ({len(items_b)} items). "
        f"Average duration shifted by {duration_delta['mean_seconds']/60:.1f} minutes."
    )

    return PeriodComparison(
        period_a_items=len(items_a),
        period_b_items=len(items_b),
        channel_deltas=channel_deltas,
        category_deltas=category_deltas,
        duration_delta=duration_delta,
        summary_text=summary_text,
    )
