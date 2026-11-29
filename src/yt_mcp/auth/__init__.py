"""Authentication and authorization module conforming to Layer 3 (SPEC-L3)."""

from yt_mcp.auth.scope_manager import (
    READ_SCOPE,
    WRITE_SCOPE,
    get_required_scopes_for_tool,
    has_sufficient_scopes,
)
from yt_mcp.auth.token_store import TokenRecord, TokenStore, RedactingFilter

__all__ = [
    "READ_SCOPE",
    "WRITE_SCOPE",
    "get_required_scopes_for_tool",
    "has_sufficient_scopes",
    "TokenRecord",
    "TokenStore",
    "RedactingFilter",
]
