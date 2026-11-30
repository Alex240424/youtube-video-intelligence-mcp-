"""Normalized data models and error definitions according to DR-1..7 and FR-0.2."""

from __future__ import annotations

import enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class ErrorCode(str, enum.Enum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND_OR_PRIVATE = "NOT_FOUND_OR_PRIVATE"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    QUOTA_BUDGET_EXCEEDED = "QUOTA_BUDGET_EXCEEDED"
    YOUTUBE_SIGNUP_REQUIRED = "YOUTUBE_SIGNUP_REQUIRED"
    RATE_LIMITED = "RATE_LIMITED"
    REAUTH_REQUIRED = "REAUTH_REQUIRED"
    NOT_ENOUGH_DATA = "NOT_ENOUGH_DATA"
    PROPOSAL_INVALID = "PROPOSAL_INVALID"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class DomainError(Exception):
    """Base domain error for YouTube MCP operations."""
    def __init__(
        self,
        code: ErrorCode | str,
        message: str,
        retryable: bool = False,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.code = str(code.value if isinstance(code, ErrorCode) else code)
        self.message = message
        self.retryable = retryable
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        res: Dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "retryable": self.retryable,
        }
        if self.details:
            res["details"] = self.details
        return res


class Video(BaseModel):
    """Normalized Video representation (DR-2)."""
    model_config = ConfigDict(extra="ignore")

    video_id: str
    title: str
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    category_id: str = "0"
    category_name: str = "General"
    channel_id: str
    channel_title: str
    published_at: str  # ISO 8601 UTC
    duration_seconds: Optional[int] = None  # None if unknown / live
    language: Optional[str] = None
    privacy_status: Optional[str] = "public"


class Channel(BaseModel):
    """Normalized Channel representation (DR-3)."""
    model_config = ConfigDict(extra="ignore")

    channel_id: str
    title: str
    description: str = ""
    handle: Optional[str] = None
    topic_keywords: List[str] = Field(default_factory=list)
    country: Optional[str] = None
    subscriber_count: Optional[int] = None
    video_count: int = 0


class UserItem(BaseModel):
    """Normalized user interaction item from likes, playlists, or subscriptions (DR-4)."""
    model_config = ConfigDict(extra="ignore")

    kind: Literal["liked", "subscription", "playlist_item"]
    item_id: str  # video_id or channel_id
    title: str
    channel_id: str
    category_id: Optional[str] = None
    duration_seconds: Optional[int] = None
    added_at: str  # ISO 8601 UTC


class PlaylistConstraints(BaseModel):
    """Structured constraints for FR-5."""
    topic: str
    total_minutes: int = Field(ge=1, le=1440)
    max_video_minutes: int = Field(ge=1, le=1440)
    language: Optional[str] = "en"


class ConstraintReport(BaseModel):
    """Audit report for playlist constraints."""
    max_video_ok: bool
    total_within_tolerance: bool
    language_ok: bool
    target_seconds: int
    achieved_seconds: int
    shortfall_seconds: int = 0
    tolerance_applied_percent: float = 10.0


class Proposal(BaseModel):
    """Two-step playlist creation proposal (DR-5)."""

    proposal_id: str
    created_at: float
    expires_at: float
    constraints: PlaylistConstraints
    videos: List[Video]
    total_seconds: int
    constraint_report: ConstraintReport
    content_hash: str

    status: Literal[
        "proposed",
        "confirmed",
        "created",
        "expired",
        "partially_created",
    ] = "proposed"

    # Set once YouTube confirms playlist creation.
    playlist_id: Optional[str] = None

    # True when a playlist-creation request may have succeeded,
    # but the provider response was uncertain.
    playlist_creation_unknown: bool = False


class SimilarityResult(BaseModel):
    """Ranked similarity score and explanation."""
    video_id: str
    title: str
    channel: str
    duration_seconds: Optional[int] = None
    score: float
    reasons: List[str] = Field(default_factory=list)


class ChannelSimilarityResult(BaseModel):
    """Ranked channel similarity score and explanation."""
    channel_id: str
    title: str
    handle: Optional[str] = None
    score: float
    reasons: List[str] = Field(default_factory=list)


class QuotaCostConfig(BaseModel):
    """Centralized quota cost table (ADR-006)."""
    videos_list: int = 1
    channels_list: int = 1
    playlists_list: int = 1
    playlist_items_list: int = 1
    subscriptions_list: int = 1
    search_list: int = 100
    playlists_insert: int = 50
    playlist_items_insert: int = 50


class QuotaStatus(BaseModel):
    """Quota transparency status (FR-0.3, NFR-QUO-1)."""
    daily_budget: int = 10000
    spent_units: int = 0
    estimated_units: int = 0
    remaining_units: int = 10000


class ToolResponse(BaseModel):
    """Standard success/failure response envelope (FR-0.2)."""
    ok: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
    quota: QuotaStatus = Field(default_factory=QuotaStatus)
