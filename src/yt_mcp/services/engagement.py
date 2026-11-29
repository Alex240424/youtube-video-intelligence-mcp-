"""Engagement analyzer service conforming to SPEC-L5-05."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from yt_mcp.config import get_config
from yt_mcp.models.user_item import UserItem
from yt_mcp.core.engagement import compute_engagement_summary, compare_engagement_periods
from yt_mcp.providers.base import Provider, CallRecord


def analyze_engagement_service(
    provider: Provider,
    scope: str = "all",
    bucket: str = "month",
    period_a: Optional[dict[str, str]] = None,
    period_b: Optional[dict[str, str]] = None,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Execute engagement analysis over user library items (SPEC-L5-05, FR-4)."""
    if scope not in ("all", "likes", "subscriptions", "playlists"):
        raise ValueError("INVALID_INPUT: Invalid scope.")
    if bucket not in ("week", "month", "year"):
        raise ValueError("INVALID_INPUT: Invalid bucket.")
    if period_b is not None and period_a is None:
        raise ValueError("INVALID_INPUT: period_b requires period_a.")
    for field, period in (("period_a", period_a), ("period_b", period_b)):
        if period is None:
            continue
        try:
            if not isinstance(period, dict) or set(period) != {"start", "end"}:
                raise ValueError()
            if not all(isinstance(period[k], str) for k in ("start", "end")):
                raise ValueError()
            start, end = (datetime.fromisoformat(period[k].replace("Z", "+00:00")) for k in ("start", "end"))
            start = start.replace(tzinfo=start.tzinfo or timezone.utc)
            end = end.replace(tzinfo=end.tzinfo or timezone.utc)
            if start >= end:
                raise ValueError()
        except (ValueError, TypeError, OverflowError):
            raise ValueError(f"INVALID_INPUT: Invalid date range in {field}; start must precede end.") from None
    cfg = get_config()
    all_calls: list[CallRecord] = []
    items: list[UserItem] = []
    coverage = {"limits": cfg.library.model_dump(), "likes_truncated": False, "subscriptions_truncated": False, "playlists_truncated": False}

    # Gather items based on scope
    if scope in ("likes", "all"):
        l_res = provider.list_liked(max_items=cfg.library.max_likes)
        all_calls.extend(l_res.calls)
        items.extend(l_res.value)
        coverage["likes_truncated"] = l_res.truncated

    if scope in ("subscriptions", "all"):
        s_res = provider.list_subscriptions(max_items=cfg.library.max_subscriptions)
        all_calls.extend(s_res.calls)
        items.extend(s_res.value)
        coverage["subscriptions_truncated"] = s_res.truncated

    if scope in ("playlists", "all"):
        pl_res = provider.list_own_playlists()
        all_calls.extend(pl_res.calls)
        coverage["playlists_truncated"] = pl_res.truncated or len(pl_res.value) > cfg.library.max_playlists
        for pl in pl_res.value[:cfg.library.max_playlists]:
            p_items_res = provider.list_playlist_items(pl.id, max_items=cfg.library.max_playlist_items)
            coverage["playlists_truncated"] |= p_items_res.truncated or pl.item_count > len(p_items_res.value)
            all_calls.extend(p_items_res.calls)
            vids = provider.get_videos([it.video_id for it in p_items_res.value])
            all_calls.extend(vids.calls)
            by_id = {v.id:v for v in vids.value}
            for it in p_items_res.value:
                items.append(UserItem(
                    kind="playlist_item",
                    video_id=it.video_id,
                    video=by_id.get(it.video_id),
                    channel=None,
                    added_at=it.added_at,
                    source_playlist_id=pl.id,
                ))

    now = datetime.now(timezone.utc)

    # Filter items if period_a is provided
    def in_period(it: UserItem, p: dict[str, str]) -> bool:
        start_str = p.get("start")
        end_str = p.get("end")
        t = it.added_at
        if t is None:
            return False
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        if start_str:
            st = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
            st = st.replace(tzinfo=st.tzinfo or timezone.utc)
            if t < st:
                return False
        if end_str:
            et = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
            et = et.replace(tzinfo=et.tzinfo or timezone.utc)
            # End exclusive (SPEC-L5-05)
            if t >= et:
                return False
        return True

    if period_a:
        a_items = [it for it in items if in_period(it, period_a)]
        summary_a = compute_engagement_summary(
            a_items,
            scope=scope,
            bucket=bucket,
            now=now,
            top_n=cfg.engagement.top_n,
            duration_buckets_minutes=cfg.engagement.duration_buckets_minutes,
        )
        if period_b:
            b_items = [it for it in items if in_period(it, period_b)]
            summary_b = compute_engagement_summary(
                b_items,
                scope=scope,
                bucket=bucket,
                now=now,
                top_n=cfg.engagement.top_n,
                duration_buckets_minutes=cfg.engagement.duration_buckets_minutes,
            )
            comparison = compare_engagement_periods(summary_a, summary_b)
            summary_a["comparison"] = comparison
            summary_a["period_a"] = dict(period_a)
            summary_a["period_b"] = {"range": dict(period_b), "summary": summary_b}

        summary_a["coverage"] = coverage
        summary_a["entries_without_timestamp"] = sum(it.added_at is None for it in items)
        return summary_a, all_calls

    summary = compute_engagement_summary(
        items,
        scope=scope,
        bucket=bucket,
        now=now,
        top_n=cfg.engagement.top_n,
        duration_buckets_minutes=cfg.engagement.duration_buckets_minutes,
    )
    summary["coverage"] = coverage
    return summary, all_calls
