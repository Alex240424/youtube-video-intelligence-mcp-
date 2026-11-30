"""Proposal model and state machine conforming to SPEC-L1-04."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


def compute_proposal_hash(user_ns: str, constraints: dict[str, Any], video_ids: list[str]) -> str:
    """Compute SHA-256 content hash over canonical JSON of user_ns, constraints, and video IDs."""
    payload = {
        "user_ns": user_ns,
        "constraints": constraints,
        "video_ids": list(video_ids),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class Proposal(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    user_ns: str
    created_at: datetime
    expires_at: datetime
    constraints: Dict[str, Any]
    videos: List[Dict[str, Any]]
    total_seconds: int
    constraint_report: Dict[str, Any]
    content_hash: str
    status: str = "proposed"  # proposed, confirmed, created, expired, partially_created
    created_items: List[str] = Field(default_factory=list)
    failed_items: List[str] = Field(default_factory=list)
    unknown_items: List[str] = Field(default_factory=list)
    not_attempted_items: List[str] = Field(default_factory=list)
    playlist_creation_unknown: bool = False
    playlist_creation_error: Optional[str] = None
    outcome_schema_version: int = 1
    playlist_id: Optional[str] = None
    playlist_url: Optional[str] = None

    def is_expired(self, now: datetime | None = None) -> bool:
        if now is None:
            now = datetime.now(timezone.utc)
        return now > self.expires_at

    def can_transition_to(self, target_status: str) -> bool:
        """Validate legal transitions according to SPEC-L1-04."""
        valid_transitions = {
            "proposed": {"confirmed", "expired"},
            "confirmed": {"created", "partially_created", "pre_creation_failed"},
            "pre_creation_failed": {"created", "partially_created", "pre_creation_failed", "expired"},
            "partially_created": {"created", "partially_created"},
            "created": set(),  # terminal
            "expired": set(),  # terminal
        }
        return target_status in valid_transitions.get(self.status, set())


def write_receipt(p: Proposal) -> dict[str, Any]:
    legacy_partial = p.outcome_schema_version == 1 and p.status == "partially_created"
    return {"status": p.status, "playlist_id": p.playlist_id, "playlist_url": p.playlist_url,
            "created_items": p.created_items, "failed_items": [] if legacy_partial else p.failed_items,
            "unknown_items": [v["id"] for v in p.videos if v["id"] not in p.created_items] if legacy_partial else p.unknown_items,
            "not_attempted_items": [] if legacy_partial else p.not_attempted_items,
            "playlist_creation_unknown": p.playlist_creation_unknown or (legacy_partial and not p.playlist_id),
            "playlist_creation_error": p.playlist_creation_error,
            "legacy_outcome_note": "Old partial receipt cannot distinguish failed, unattempted and unknown items." if legacy_partial else None,
            "reconciliation_required": p.status in ("partially_created",) or p.playlist_creation_unknown}
