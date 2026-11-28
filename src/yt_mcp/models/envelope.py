"""Unified tool result envelope and domain errors conforming to SPEC-L0-01 and SPEC-L0-02."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


class ErrorCode(str, Enum):
    INVALID_INPUT = "INVALID_INPUT"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    BUDGET_INSUFFICIENT = "BUDGET_INSUFFICIENT"
    SIGNUP_REQUIRED = "SIGNUP_REQUIRED"
    NOT_FOUND_OR_PRIVATE = "NOT_FOUND_OR_PRIVATE"
    RATE_LIMITED = "RATE_LIMITED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    AUTH_EXPIRED = "AUTH_EXPIRED"
    INSUFFICIENT_SCOPE = "INSUFFICIENT_SCOPE"
    API_UNAVAILABLE = "API_UNAVAILABLE"
    NOT_ENOUGH_DATA = "NOT_ENOUGH_DATA"
    PROPOSAL_INVALID = "PROPOSAL_INVALID"
    CONSTRAINTS_UNSATISFIABLE = "CONSTRAINTS_UNSATISFIABLE"
    PARTIAL_FAILURE = "PARTIAL_FAILURE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


DEFAULT_NEXT_STEPS: dict[ErrorCode, str] = {
    ErrorCode.INVALID_INPUT: "Fix the named field and retry.",
    ErrorCode.QUOTA_EXCEEDED: "Retry after the reset at midnight Pacific Time.",
    ErrorCode.BUDGET_INSUFFICIENT: "Reduce scope or wait for reset.",
    ErrorCode.SIGNUP_REQUIRED: "Create a YouTube channel on this Google account, then retry.",
    ErrorCode.NOT_FOUND_OR_PRIVATE: "Check the link and the video's visibility.",
    ErrorCode.RATE_LIMITED: "Wait and retry.",
    ErrorCode.AUTH_REQUIRED: "Run the authorisation step: python -m yt_mcp.auth.cli --client-secrets PATH",
    ErrorCode.AUTH_EXPIRED: "Re-authorise the Google account: python -m yt_mcp.auth.cli --client-secrets PATH",
    ErrorCode.INSUFFICIENT_SCOPE: "Grant the named write scope: python -m yt_mcp.auth.cli --client-secrets PATH --write",
    ErrorCode.API_UNAVAILABLE: "Retry shortly.",
    ErrorCode.NOT_ENOUGH_DATA: "Like videos, subscribe or build playlists, then retry.",
    ErrorCode.PROPOSAL_INVALID: "Create a new proposal.",
    ErrorCode.CONSTRAINTS_UNSATISFIABLE: "Relax a named constraint.",
    ErrorCode.PARTIAL_FAILURE: "Inspect the actual playlist and reconcile missing items before any further write.",
    ErrorCode.INTERNAL_ERROR: "Report the issue.",
}


class DomainError(BaseModel):
    model_config = ConfigDict(frozen=True)
    code: ErrorCode
    message: str
    retryable: bool
    field: Optional[str] = None
    next_step: str
    details: Dict[str, Any] = Field(default_factory=dict)


class QuotaInfo(BaseModel):
    model_config = ConfigDict(frozen=True)
    spent: int = 0
    remaining: int = 10000
    cache_hits: int = 0


class ToolResponse(BaseModel):
    model_config = ConfigDict(frozen=True)
    ok: bool
    data: Optional[Any] = None
    text: Optional[str] = None
    error: Optional[DomainError] = None
    quota: QuotaInfo = Field(default_factory=QuotaInfo)


def success_response(data: Any, text: str, quota: QuotaInfo) -> ToolResponse:
    """Construct an immutable success envelope (SPEC-L0-01)."""
    # Enforce text <= 500 characters
    if len(text) > 500:
        text = text[:497] + "..."
    return ToolResponse(ok=True, data=data, text=text, error=None, quota=quota)


def error_response(
    code: ErrorCode,
    message: str,
    retryable: bool | None = None,
    field: str | None = None,
    next_step: str | None = None,
    quota: QuotaInfo | None = None,
    details: dict[str, Any] | None = None,
) -> ToolResponse:
    """Construct an immutable domain error envelope (SPEC-L0-01, SPEC-L0-02)."""
    if retryable is None:
        retryable = code in (ErrorCode.RATE_LIMITED, ErrorCode.API_UNAVAILABLE)
    if next_step is None:
        next_step = DEFAULT_NEXT_STEPS.get(code, "Review the error and retry.")
    err = DomainError(
        code=code,
        message=message,
        retryable=retryable,
        field=field,
        next_step=next_step,
        details=details or {},
    )
    return ToolResponse(
        ok=False,
        data=None,
        text=None,
        error=err,
        quota=quota or QuotaInfo(),
    )
