"""Proposal store and transition manager conforming to SPEC-L1-04 and SPEC-L6-07."""

from __future__ import annotations

from datetime import datetime, timezone
import threading
from typing import Any, Dict, Optional
from yt_mcp.models.proposal import Proposal, compute_proposal_hash


class ProposalStore:
    """Thread-safe store for playlist proposals with hash verification (SPEC-L1-04)."""

    def __init__(self):
        self._store: dict[str, Proposal] = {}
        self._lock = threading.Lock()

    def _purge_expired(self):
        for pid, p in list(self._store.items()):
            if p.status in ('proposed', 'expired') and not p.playlist_id and p.is_expired():
                del self._store[pid]

    def save(self, proposal: Proposal) -> None:
        with self._lock:
            self._purge_expired()
            self._store[proposal.id] = proposal.model_copy(deep=True)

    def get(self, proposal_id: str, user_ns: str) -> Optional[Proposal]:
        with self._lock:
            self._purge_expired()
            p = self._store.get(proposal_id)
            if not p:
                return None
            if p.user_ns != user_ns:
                # Disallow cross-user access without revealing ID existence (SPEC-L1-04)
                return None
            return p.model_copy(deep=True)

    def get_and_validate(
        self,
        proposal_id: str,
        user_ns: str,
        confirmation_token: Optional[str] = None,
        now: Optional[datetime] = None,
        allow_created: bool = False,
    ) -> Proposal:
        """Validate proposal existence, ownership, expiration, content hash, and status."""
        p = self.get(proposal_id, user_ns)
        if not p:
            raise ValueError("PROPOSAL_INVALID: Proposal does not exist or access denied.")

        # Verify content hash integrity
        v_ids = [v["id"] for v in p.videos]
        expected_hash = compute_proposal_hash(p.user_ns, p.constraints, v_ids)
        if p.content_hash != expected_hash:
            raise ValueError("PROPOSAL_INVALID: Proposal content hash mismatch (corrupted or tampered proposal).")

        # Verify confirmation token if provided
        if confirmation_token is not None and confirmation_token != p.content_hash:
            raise ValueError("PROPOSAL_INVALID: Invalid confirmation token.")

        if p.status == "created" and allow_created:
            return p.model_copy(deep=True)

        if p.status not in ("proposed", "partially_created", "pre_creation_failed"):
            raise ValueError(f"PROPOSAL_INVALID: Proposal is in terminal or invalid state '{p.status}'.")

        if p.is_expired(now):
            # Transition to expired
            if p.status == "proposed":
                with self._lock:
                    expired_p = p.model_copy(update={"status": "expired"}, deep=True)
                    self._store[p.id] = expired_p
            raise ValueError("PROPOSAL_INVALID: Proposal has expired.")

        return p

    def update_status(self, proposal_id: str, new_status: str) -> Proposal:
        with self._lock:
            p = self._store[proposal_id]
            updated = p.model_copy(update={"status": new_status}, deep=True)
            self._store[proposal_id] = updated
            return updated

    def record_progress(
        self,
        proposal_id: str,
        playlist_id: str,
        playlist_url: str,
        created_items: list[str],
        failed_items: list[str],
        final_status: str,
        **outcomes,
    ) -> Proposal:
        with self._lock:
            p = self._store[proposal_id]
            updated = p.model_copy(update={"status": final_status, "playlist_id": playlist_id,
                "playlist_url": playlist_url, "created_items": list(created_items), "failed_items": list(failed_items),
                **outcomes}, deep=True)
            self._store[proposal_id] = updated
            return updated
