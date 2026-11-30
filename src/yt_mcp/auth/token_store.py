"""Token storage, redaction filter, and auth manager conforming to SPEC-L3-02, SPEC-L3-03, SPEC-L3-04."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
import json
import logging
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from yt_mcp.auth.scope_manager import READ_SCOPE, WRITE_SCOPE

TOKEN_PATTERN = re.compile(r"(ya29\.[a-zA-Z0-9_\-]+|1//[a-zA-Z0-9_\-]+|AIza[a-zA-Z0-9_\-]+)")


class RedactingFilter(logging.Filter):
    """Logging filter that redacts access tokens, refresh tokens, and API keys (SPEC-L3-04)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = TOKEN_PATTERN.sub("[REDACTED_SECRET]", record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: (TOKEN_PATTERN.sub("[REDACTED_SECRET]", v) if isinstance(v, str) else v)
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    TOKEN_PATTERN.sub("[REDACTED_SECRET]", a) if isinstance(a, str) else a
                    for a in record.args
                )
        return True


class TokenRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    access_token: str = Field(repr=False)
    refresh_token: Optional[str] = Field(default=None, repr=False)
    scopes: List[str] = Field(default_factory=list)
    issued_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_in: int = 3600
    client_secrets_path: Optional[str] = Field(default=None, repr=False)
    authorization_id: Optional[str] = Field(default=None, repr=False)

    def session_id(self) -> str:
        # Legacy records receive a stable local namespace without exposing token material.
        import hashlib
        return self.authorization_id or hashlib.sha256((self.refresh_token or self.access_token).encode()).hexdigest()

    def is_expired(self, now: datetime | None = None) -> bool:
        if now is None:
            now = datetime.now(timezone.utc)
        age = (now - self.issued_at).total_seconds()
        return age >= self.expires_in

    def public_timing(self, now: datetime | None = None) -> dict[str, Any]:
        """Diagnostic timestamps only; never include credential identifiers."""
        now = now or datetime.now(timezone.utc)
        expires = self.issued_at + timedelta(seconds=self.expires_in)
        return {"issued_at": self.issued_at.isoformat(), "expires_at": expires.isoformat(),
                "remaining_seconds": max(0, int((expires-now).total_seconds())),
                "refresh_token_available": bool(self.refresh_token),
                "locally_expired": self.is_expired(now)}

    def age_days(self, now: datetime | None = None) -> float:
        if now is None:
            now = datetime.now(timezone.utc)
        return (now - self.issued_at).total_seconds() / 86400.0


class TokenStore:
    """Secure per-user token storage outside repository tree (SPEC-L3-02)."""

    def __init__(self, storage_path: Path | str | None = None):
        if storage_path is None:
            # Use home or appdata directory
            base_dir = Path.home() / ".config" / "yt_mcp"
            try:
                base_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
                if os.name == "posix":
                    os.chmod(base_dir, 0o700)
            except OSError:
                raise RuntimeError("Cannot create secure token directory")
            storage_path = base_dir / "tokens.json"
            if os.name == "posix" and storage_path.exists():
                os.chmod(storage_path, 0o600)

        self.storage_path = Path(storage_path)
        self._tokens: dict[str, TokenRecord] = {}
        self._load()

    @contextmanager
    def _file_lock(self):
        """Acquire a cross-process lock for token-store operations."""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.storage_path.with_name(
            self.storage_path.name + ".lock"
        )

        with open(lock_path, "a+b") as lock_file:
            if os.name == "nt":
                import msvcrt

                lock_file.seek(0)
                if not lock_file.read(1):
                    lock_file.seek(0)
                    lock_file.write(b"\x00")
                    lock_file.flush()

                lock_file.seek(0)
                msvcrt.locking(
                    lock_file.fileno(), msvcrt.LK_LOCK, 1
                )
                try:
                    yield
                finally:
                    lock_file.seek(0)
                    msvcrt.locking(
                        lock_file.fileno(), msvcrt.LK_UNLCK, 1
                    )
            else:
                import fcntl

                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    def _reload_locked(self) -> None:
        """Reload persisted state while holding the file lock."""
        self._tokens = {}
        self._load()

    def _load(self) -> None:
        """Load token records without silently accepting corrupted state."""
        if not self.storage_path.is_file():
            return

        loaded_tokens: dict[str, TokenRecord] = {}

        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                raw = json.load(f)

            if not isinstance(raw, dict):
                raise ValueError("Token store must contain a JSON object.")

            for ns, t in raw.items():
                if not isinstance(ns, str) or not isinstance(t, dict):
                    raise ValueError("Invalid token record structure.")

                pub = datetime.fromisoformat(t["issued_at"])

                loaded_tokens[ns] = TokenRecord(
                    access_token=t["access_token"],
                    refresh_token=t.get("refresh_token"),
                    scopes=t.get("scopes", []),
                    issued_at=pub,
                    expires_in=t.get("expires_in", 3600),
                    client_secrets_path=t.get("client_secrets_path"),
                    authorization_id=t.get("authorization_id"),
                )

        except Exception:
            self._tokens = {}
            raise RuntimeError(
                "Token store could not be loaded because the file is "
                "unreadable or contains invalid data. Check the local "
                "token file and re-authorize if necessary."
            ) from None

        self._tokens = loaded_tokens

    def _save(self) -> None:
        data = {}
        for ns, t in self._tokens.items():
            data[ns] = {
                "access_token": t.access_token,
                "refresh_token": t.refresh_token,
                "scopes": t.scopes,
                "issued_at": t.issued_at.isoformat(),
                "expires_in": t.expires_in,
                "client_secrets_path": t.client_secrets_path,
                "authorization_id": t.authorization_id,
            }
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_name = tempfile.mkstemp(prefix=".tokens-", dir=self.storage_path.parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temp_name, self.storage_path)
                if os.name == "posix":
                    os.chmod(self.storage_path, 0o600)
            finally:
                if os.path.exists(temp_name):
                    os.unlink(temp_name)
        except OSError:
            raise RuntimeError("Could not save token securely")

    def get_token(self, user_ns: str) -> Optional[TokenRecord]:
        with self._file_lock():
            self._reload_locked()
            return self._tokens.get(user_ns)

    def save_token(self, user_ns: str, token: TokenRecord) -> None:
        with self._file_lock():
            self._reload_locked()
            previous = self._tokens.get(user_ns)
            self._tokens[user_ns] = token
            try:
                self._save()
            except Exception:
                if previous is None:
                    self._tokens.pop(user_ns, None)
                else:
                    self._tokens[user_ns] = previous
                raise

    def save_token_if_unchanged(
        self,
        user_ns: str,
        expected: TokenRecord,
        replacement: TokenRecord,
    ) -> bool:
        """Save only if the persisted token still matches the expected snapshot."""
        with self._file_lock():
            self._reload_locked()
            current = self._tokens.get(user_ns)

            if current != expected:
                return False

            self._tokens[user_ns] = replacement
            try:
                self._save()
            except Exception:
                self._tokens[user_ns] = current
                raise

            return True

    def revoke_token(self, user_ns: str) -> None:
        with self._file_lock():
            self._reload_locked()
            if user_ns not in self._tokens:
                return

            previous = self._tokens.pop(user_ns)
            try:
                self._save()
            except Exception:
                self._tokens[user_ns] = previous
                raise
