"""Proposal store and transition manager conforming to SPEC-L1-04 and SPEC-L6-07."""

from __future__ import annotations

from datetime import datetime
import threading
from typing import Optional
from yt_mcp.models.proposal import Proposal, compute_proposal_hash, thaw


class ProposalStore:
    """Thread-safe store for playlist proposals with hash verification (SPEC-L1-04)."""

    def __init__(self):
        self._store: dict[str, Proposal] = {}
        self._claimed: set[str] = set()
        self._lock = threading.Lock()

    def _purge_expired(self):
        for pid, p in list(self._store.items()):
            if pid not in self._claimed and p.status in ("proposed", "expired") and not p.playlist_id and p.is_expired():
                del self._store[pid]

    def save(self, proposal: Proposal) -> None:
        with self._lock:
            self._purge_expired()
            self._store[proposal.id] = proposal.model_copy(deep=True)

    def get(self, proposal_id: str, user_ns: str) -> Optional[Proposal]:
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            return None
        if not isinstance(user_ns, str) or not user_ns.strip():
            return None
        with self._lock:
            self._purge_expired()
            p = self._store.get(proposal_id)
            if not p or p.user_ns != user_ns:
                return None
            return p.model_copy(deep=True)

    @staticmethod
    def _validate_proposal(
        p: Optional[Proposal],
        confirmation_token: Optional[str] = None,
        now: Optional[datetime] = None,
        allow_created: bool = False,
        require_token: bool = False,
    ) -> Proposal:
        if not p:
            raise ValueError("PROPOSAL_INVALID: Proposal does not exist or access denied.")

        v_ids = [v["id"] for v in thaw(p.videos)]
        expected_hash = compute_proposal_hash(p.user_ns, thaw(p.constraints), v_ids)
        if p.content_hash != expected_hash:
            raise ValueError("PROPOSAL_INVALID: Proposal content hash mismatch (corrupted or tampered proposal).")

        if require_token and (not isinstance(confirmation_token, str) or not confirmation_token.strip()):
            raise ValueError("PROPOSAL_INVALID: Missing or empty confirmation token.")
        if confirmation_token is not None and confirmation_token != p.content_hash:
            raise ValueError("PROPOSAL_INVALID: Invalid confirmation token.")

        if p.status == "created" and allow_created:
            return p.model_copy(deep=True)

        if p.status not in ("proposed", "confirmed", "partially_created"):
            raise ValueError(f"PROPOSAL_INVALID: Proposal is in terminal or invalid state '{p.status}'.")

        if p.is_expired(now):
            raise ValueError("PROPOSAL_INVALID: Proposal has expired.")

        return p.model_copy(deep=True)

    def get_and_validate(
        self,
        proposal_id: str,
        user_ns: str,
        confirmation_token: Optional[str] = None,
        now: Optional[datetime] = None,
        allow_created: bool = False,
        require_token: bool = False,
    ) -> Proposal:
        """Validate proposal existence, ownership, expiration, content hash, and status."""
        with self._lock:
            self._purge_expired()
            raw = self._store.get(proposal_id)
            p = raw if (raw and raw.user_ns == user_ns) else None
            validated = self._validate_proposal(
                p,
                confirmation_token=confirmation_token,
                now=now,
                allow_created=allow_created,
                require_token=require_token,
            )
            if p is not None and p.status == "proposed" and p.is_expired(now):
                expired_p = p.model_copy(update={"status": "expired"}, deep=True)
                self._store[p.id] = expired_p
            return validated

    def claim_write(
        self,
        proposal_id: str,
        user_ns: str,
        confirmation_token: str,
        now: Optional[datetime] = None,
    ) -> bool:
        with self._lock:
            self._purge_expired()
            raw = self._store.get(proposal_id)
            p = raw if (raw and raw.user_ns == user_ns) else None
            validated = self._validate_proposal(
                p,
                confirmation_token=confirmation_token,
                now=now,
                allow_created=True,
                require_token=True,
            )
            if validated.status == "created":
                return False
            if proposal_id in self._claimed or validated.status == "partially_created" or validated.playlist_creation_unknown:
                raise ValueError("PROPOSAL_INVALID: Write already in progress or outcome uncertain; reconcile manually.")
            self._claimed.add(proposal_id)
            return True

    def release_write(self, proposal_id: str) -> None:
        with self._lock:
            self._claimed.discard(proposal_id)

    def update_status(self, proposal_id: str, new_status: str) -> Proposal:
        with self._lock:
            if proposal_id not in self._store:
                raise ValueError("PROPOSAL_INVALID: Proposal missing.")
            p = self._store[proposal_id]
            if p.status != new_status and not p.can_transition_to(new_status):
                raise ValueError(f"PROPOSAL_INVALID: Illegal status transition '{p.status}' -> '{new_status}'.")
            updated = p.model_copy(update={"status": new_status}, deep=True)
            self._store[proposal_id] = updated
            return updated.model_copy(deep=True)

    def record_progress(
        self,
        proposal_id: str,
        playlist_id: Optional[str],
        playlist_url: Optional[str],
        created_items: list[str],
        failed_items: list[str],
        final_status: str,
        **outcomes,
    ) -> Proposal:
        with self._lock:
            if proposal_id not in self._store:
                raise ValueError("PROPOSAL_INVALID: Proposal missing.")
            p = self._store[proposal_id]
            if p.status != final_status and not p.can_transition_to(final_status):
                raise ValueError(f"PROPOSAL_INVALID: Illegal status transition '{p.status}' -> '{final_status}'.")
            updated = p.model_copy(
                update={
                    "status": final_status,
                    "playlist_id": playlist_id,
                    "playlist_url": playlist_url,
                    "created_items": list(created_items),
                    "failed_items": list(failed_items),
                    **outcomes,
                },
                deep=True,
            )
            self._store[proposal_id] = updated
            return updated.model_copy(deep=True)
