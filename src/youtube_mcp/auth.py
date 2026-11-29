"""OAuth 2.0 Token Manager and scope management implementing NFR-SEC-1 and IF-10..12 (Task T-18)."""

from __future__ import annotations

import time
from typing import Callable, List, Optional

from youtube_mcp.models import DomainError, ErrorCode

READ_SCOPES: List[str] = [
    "https://www.googleapis.com/auth/youtube.readonly",
]

WRITE_SCOPES: List[str] = [
    "https://www.googleapis.com/auth/youtube",
]


class TokenManager:
    """Manages OAuth 2.0 tokens, expiry checks, and scope boundaries."""

    def __init__(
        self,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        expires_at: Optional[float] = None,
        clock: Optional[Callable[[], float]] = None,
        scopes: Optional[List[str]] = None,
    ):
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._expires_at = expires_at or 0.0
        self._clock = clock or time.time
        self.scopes = scopes or READ_SCOPES.copy()

    def is_expired(self) -> bool:
        """Check if current access token is expired based on injected clock."""
        if not self._access_token:
            return True
        return self._clock() >= self._expires_at

    def get_access_token(self, required_scope: str = "read") -> str:
        """Obtain valid access token for required scope or raise REAUTH_REQUIRED (IF-12)."""
        if required_scope == "write" and "https://www.googleapis.com/auth/youtube" not in self.scopes:
            raise DomainError(
                code=ErrorCode.REAUTH_REQUIRED,
                message="Write scope (https://www.googleapis.com/auth/youtube) required for playlist creation.",
                retryable=False,
            )

        if not self._access_token or self.is_expired():
            # In testing mode, if token expired and refresh fails, require re-auth
            raise DomainError(
                code=ErrorCode.REAUTH_REQUIRED,
                message="Google OAuth 2.0 access token has expired or is missing. Please re-authenticate.",
                retryable=False,
                details={"scope_needed": required_scope},
            )

        return self._access_token

    def set_tokens(
        self,
        access_token: str,
        expires_in_seconds: float,
        refresh_token: Optional[str] = None,
        scopes: Optional[List[str]] = None,
    ) -> None:
        """Update tokens and expiration."""
        self._access_token = access_token
        self._expires_at = self._clock() + expires_in_seconds
        if refresh_token:
            self._refresh_token = refresh_token
        if scopes:
            self.scopes = scopes

    def __repr__(self) -> str:
        status = "valid" if not self.is_expired() else "expired"
        return f"<TokenManager status={status} access_token=[REDACTED] refresh_token=[REDACTED]>"

    def __str__(self) -> str:
        return self.__repr__()
