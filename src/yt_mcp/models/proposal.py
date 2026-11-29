"""Proposal model and state machine conforming to SPEC-L1-04."""

from __future__ import annotations

import copy
from datetime import datetime, timezone
import hashlib
import json
from types import MappingProxyType
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


def _freeze(value: Any) -> Any:
    if isinstance(value, MappingProxyType):
        return value
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    return value


def thaw(value: Any) -> Any:
    if isinstance(value, MappingProxyType):
        return {k: thaw(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [thaw(v) for v in value]
    if isinstance(value, dict):
        return {k: thaw(v) for k, v in value.items()}
    return copy.deepcopy(value)


def compute_proposal_hash(user_ns: str, constraints: dict[str, Any], video_ids: list[str]) -> str:
    """Compute SHA-256 content hash over canonical JSON of user_ns, constraints, and ordered video IDs."""
    payload = {
        "user_ns": user_ns,
        "constraints": thaw(constraints),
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
    constraints: Any
    videos: Any
    total_seconds: int
    constraint_report: Any
    content_hash: str
    status: str = "proposed"  # proposed, confirmed, created, expired, partially_created
    created_items: Any = Field(default_factory=tuple)
    failed_items: Any = Field(default_factory=tuple)
    unknown_items: Any = Field(default_factory=tuple)
    not_attempted_items: Any = Field(default_factory=tuple)
    playlist_creation_unknown: bool = False
    playlist_creation_error: Optional[str] = None
    outcome_schema_version: int = 1
    playlist_id: Optional[str] = None
    playlist_url: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def _freeze_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            frozen = dict(data)
            for key in (
                "constraints",
                "videos",
                "constraint_report",
                "created_items",
                "failed_items",
                "unknown_items",
                "not_attempted_items",
            ):
                if key in frozen and frozen[key] is not None:
                    frozen[key] = _freeze(copy.deepcopy(frozen[key]))
            return frozen
        return data

    def model_copy(self, *, update: dict[str, Any] | None = None, deep: bool = False) -> "Proposal":
        if not deep:
            return super().model_copy(update=update, deep=False)
        data = {
            "id": self.id,
            "user_ns": self.user_ns,
            "created_at": copy.deepcopy(self.created_at),
            "expires_at": copy.deepcopy(self.expires_at),
            "constraints": copy.deepcopy(thaw(self.constraints)),
            "videos": copy.deepcopy(thaw(self.videos)),
            "total_seconds": self.total_seconds,
            "constraint_report": copy.deepcopy(thaw(self.constraint_report)),
            "content_hash": self.content_hash,
            "status": self.status,
            "created_items": copy.deepcopy(thaw(self.created_items)),
            "failed_items": copy.deepcopy(thaw(self.failed_items)),
            "unknown_items": copy.deepcopy(thaw(self.unknown_items)),
            "not_attempted_items": copy.deepcopy(thaw(self.not_attempted_items)),
            "playlist_creation_unknown": self.playlist_creation_unknown,
            "playlist_creation_error": self.playlist_creation_error,
            "outcome_schema_version": self.outcome_schema_version,
            "playlist_id": self.playlist_id,
            "playlist_url": self.playlist_url,
        }
        if update:
            for k, v in update.items():
                data[k] = copy.deepcopy(thaw(v))
        return self.__class__(**data)

    def __deepcopy__(self, memo: dict[int, Any] | None = None) -> "Proposal":
        cls = self.__class__
        data = {
            "id": self.id,
            "user_ns": self.user_ns,
            "created_at": copy.deepcopy(self.created_at, memo),
            "expires_at": copy.deepcopy(self.expires_at, memo),
            "constraints": copy.deepcopy(thaw(self.constraints), memo),
            "videos": copy.deepcopy(thaw(self.videos), memo),
            "total_seconds": self.total_seconds,
            "constraint_report": copy.deepcopy(thaw(self.constraint_report), memo),
            "content_hash": self.content_hash,
            "status": self.status,
            "created_items": copy.deepcopy(thaw(self.created_items), memo),
            "failed_items": copy.deepcopy(thaw(self.failed_items), memo),
            "unknown_items": copy.deepcopy(thaw(self.unknown_items), memo),
            "not_attempted_items": copy.deepcopy(thaw(self.not_attempted_items), memo),
            "playlist_creation_unknown": self.playlist_creation_unknown,
            "playlist_creation_error": self.playlist_creation_error,
            "outcome_schema_version": self.outcome_schema_version,
            "playlist_id": self.playlist_id,
            "playlist_url": self.playlist_url,
        }
        return cls(**data)

    def model_dump(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        raw = super().model_dump(*args, **kwargs)
        return thaw(raw)

    def model_dump_json(self, *args: Any, **kwargs: Any) -> str:
        dumped = self.model_dump()
        for k, v in list(dumped.items()):
            if isinstance(v, datetime):
                dumped[k] = v.isoformat()
        indent = kwargs.get("indent", None)
        return json.dumps(dumped, indent=indent)

    def is_expired(self, now: datetime | None = None) -> bool:
        if now is None:
            now = datetime.now(timezone.utc)
        return now > self.expires_at

    def can_transition_to(self, target_status: str) -> bool:
        """Validate legal transitions according to SPEC-L1-04."""
        valid_transitions = {
            "proposed": {"confirmed", "expired"},
            "confirmed": {"created", "partially_created"},
            "partially_created": {"created", "partially_created"},
            "created": set(),  # terminal
            "expired": set(),  # terminal
        }
        return target_status in valid_transitions.get(self.status, set())


def write_receipt(p: Proposal) -> dict[str, Any]:
    legacy_partial = p.outcome_schema_version == 1 and p.status == "partially_created"
    videos = thaw(p.videos)
    created_items = list(thaw(p.created_items))
    failed_items = list(thaw(p.failed_items))
    unknown_items = list(thaw(p.unknown_items))
    not_attempted_items = list(thaw(p.not_attempted_items))
    return {
        "status": p.status,
        "playlist_id": p.playlist_id,
        "playlist_url": p.playlist_url,
        "created_items": created_items,
        "failed_items": [] if legacy_partial else failed_items,
        "unknown_items": [v["id"] for v in videos if v["id"] not in created_items] if legacy_partial else unknown_items,
        "not_attempted_items": [] if legacy_partial else not_attempted_items,
        "playlist_creation_unknown": p.playlist_creation_unknown or (legacy_partial and not p.playlist_id),
        "playlist_creation_error": p.playlist_creation_error,
        "legacy_outcome_note": "Old partial receipt cannot distinguish failed, unattempted and unknown items." if legacy_partial else None,
        "reconciliation_required": p.status != "created",
    }
