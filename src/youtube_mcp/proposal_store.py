
"""Proposal Store managing server-side proposal lifecycle and confirmation gates (Task T-23, ADR-009)."""

from __future__ import annotations

import threading
import time
from typing import Dict

from youtube_mcp.models import DomainError, ErrorCode, Proposal
from youtube_mcp.playlist_planner import verify_proposal_hash


class ProposalStore:
    """Thread-safe storage and validation of playlist proposals."""

    def __init__(self):
        self._proposals: Dict[str, Proposal] = {}
        self._claimed: set[str] = set()
        self._lock = threading.Lock()

    def store_proposal(self, proposal: Proposal) -> None:
        """Store an independent copy of a proposed playlist."""
        with self._lock:
            self._proposals[proposal.proposal_id] = proposal.model_copy(deep=True)

    def _validate_locked(
        self,
        proposal_id: str,
        confirmed: bool,
        allowed_statuses: tuple[str, ...],
    ) -> Proposal:
        """Validate a proposal while the caller holds the store lock."""

        proposal = self._proposals.get(proposal_id)

        if proposal is None:
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=f"Proposal not found: '{proposal_id}'",
                details={"proposal_id": proposal_id},
            )

        if confirmed is not True:
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=(
                    "Playlist creation rejected: Explicit user confirmation "
                    "is required (confirmed must be true)."
                ),
                details={"proposal_id": proposal_id},
            )

        if proposal.status not in allowed_statuses:
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=(
                    f"Proposal '{proposal_id}' has already been "
                    f"{proposal.status} and cannot be reused."
                ),
                details={"status": proposal.status},
            )

        now = time.time()

        if now > proposal.expires_at:
            proposal.status = "expired"
            self._claimed.discard(proposal_id)

            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=(
                    f"Proposal '{proposal_id}' has expired. "
                    "Please generate a new proposal."
                ),
                details={
                    "expires_at": proposal.expires_at,
                    "now": now,
                },
            )

        if not verify_proposal_hash(proposal):
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=(
                    f"Proposal '{proposal_id}' content hash mismatch. "
                    "Proposal data may have been tampered with."
                ),
                details={"proposal_id": proposal_id},
            )

        return proposal

    def get_and_validate(
        self,
        proposal_id: str,
        confirmed: bool,
        allow_created: bool = False,
    ) -> Proposal:
        """Retrieve and validate a proposal without exposing stored state."""

        allowed_statuses = (
            ("proposed", "created", "partially_created")
            if allow_created
            else ("proposed",)
        )

        with self._lock:
            proposal = self._validate_locked(
                proposal_id,
                confirmed,
                allowed_statuses,
            )
            return proposal.model_copy(deep=True)

    def claim_write(
        self,
        proposal_id: str,
        confirmed: bool,
    ) -> Proposal:
        """
        Atomically validate and claim a proposal for playlist creation.

        Only one caller can claim a proposal. A claimed proposal cannot
        be claimed again, even by another concurrent request.
        """

        with self._lock:
            proposal = self._validate_locked(
                proposal_id,
                confirmed,
                ("proposed",),
            )

            if proposal_id in self._claimed:
                raise DomainError(
                    code=ErrorCode.PROPOSAL_INVALID,
                    message=(
                        f"Proposal '{proposal_id}' is already being "
                        "processed. Duplicate creation is blocked."
                    ),
                    details={"proposal_id": proposal_id},
                )

            self._claimed.add(proposal_id)

            return proposal.model_copy(deep=True)

    def release_write(self, proposal_id: str) -> None:
        """
        Release a claim when it is safe to retry.

        This must only be called when no external playlist write
        has been attempted.
        """

        with self._lock:
            proposal = self._proposals.get(proposal_id)

            if proposal is not None and proposal.status == "proposed":
                self._claimed.discard(proposal_id)

    def mark_playlist_creation_unknown(self, proposal_id: str) -> None:
        """
        Record an uncertain playlist creation result.

        The proposal is permanently blocked from another creation attempt
        because the external request may already have succeeded.
        """

        with self._lock:
            proposal = self._proposals.get(proposal_id)

            if proposal is None:
                return

            proposal.status = "partially_created"
            proposal.playlist_creation_unknown = True
            self._claimed.discard(proposal_id)

    def record_playlist_created(
        self,
        proposal_id: str,
        playlist_id: str,
    ) -> None:
        """Record the playlist ID without completing the proposal lifecycle."""

        with self._lock:
            proposal = self._proposals.get(proposal_id)

            if proposal is None:
                raise DomainError(
                    code=ErrorCode.PROPOSAL_INVALID,
                    message=f"Proposal not found: '{proposal_id}'",
                    details={"proposal_id": proposal_id},
                )

            proposal.playlist_id = playlist_id
            proposal.playlist_creation_unknown = False

            # Keep status as "proposed" and retain the write claim.
            # mark_created() or mark_partially_created() completes the lifecycle.
    def mark_partially_created(self, proposal_id: str) -> None:
        """Record that the playlist exists but some item writes failed."""

        with self._lock:
            proposal = self._proposals.get(proposal_id)

            if proposal is None:
                return

            proposal.status = "partially_created"
            self._claimed.discard(proposal_id)

    def mark_created(self, proposal_id: str) -> None:
        """Preserve the existing API for marking a proposal as created."""

        with self._lock:
            proposal = self._proposals.get(proposal_id)

            if proposal is not None:
                proposal.status = "created"
                proposal.playlist_creation_unknown = False
                self._claimed.discard(proposal_id)
