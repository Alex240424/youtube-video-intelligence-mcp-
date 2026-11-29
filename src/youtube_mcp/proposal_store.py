"""Proposal Store managing server-side proposal lifecycle and confirmation gates (Task T-23, ADR-009)."""

from __future__ import annotations

import threading
import time
from typing import Dict, Optional

from youtube_mcp.models import DomainError, ErrorCode, Proposal
from youtube_mcp.playlist_planner import verify_proposal_hash


class ProposalStore:
    """Thread-safe storage and validation of uncommitted playlist proposals (FR-5.8)."""

    def __init__(self):
        self._proposals: Dict[str, Proposal] = {}
        self._lock = threading.Lock()

    def store_proposal(self, proposal: Proposal) -> None:
        """Store a proposed playlist."""
        with self._lock:
            self._proposals[proposal.proposal_id] = proposal

    def get_and_validate(
        self,
        proposal_id: str,
        confirmed: bool,
        allow_created: bool = False,
    ) -> Proposal:
        """Retrieve and cryptographically validate a proposal before write execution (CON-8, CON-9)."""
        now = time.time()

        with self._lock:
            proposal = self._proposals.get(proposal_id)

        if not proposal:
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=f"Proposal not found: '{proposal_id}'",
                details={"proposal_id": proposal_id},
            )

        if not confirmed:
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message="Playlist creation rejected: Explicit user confirmation required (confirmed must be true).",
                details={"proposal_id": proposal_id},
            )

        allowed_statuses = ("proposed", "created") if allow_created else ("proposed",)
        if proposal.status not in allowed_statuses:
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=f"Proposal '{proposal_id}' has already been {proposal.status} and cannot be reused.",
                details={"status": proposal.status},
            )

        if now > proposal.expires_at:
            proposal.status = "expired"
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=f"Proposal '{proposal_id}' has expired. Please generate a new proposal.",
                details={"expires_at": proposal.expires_at, "now": now},
            )

        # Content hash verification
        if not verify_proposal_hash(proposal):
            raise DomainError(
                code=ErrorCode.PROPOSAL_INVALID,
                message=f"Proposal '{proposal_id}' content hash mismatch. Proposal data may have been tampered with.",
                details={"proposal_id": proposal_id},
            )

        return proposal

    def mark_created(self, proposal_id: str) -> None:
        """Mark proposal as successfully created."""
        with self._lock:
            if proposal_id in self._proposals:
                self._proposals[proposal_id].status = "created"
