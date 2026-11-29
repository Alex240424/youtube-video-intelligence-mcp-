"""Credential-session-scoped durable proposals and conservative write claims.

A crash or ambiguous write leaves the claim intact; it must never be replayed
blindly. Complete receipts remain readable and idempotent after a restart.
"""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sqlite3
from yt_mcp.models.proposal import Proposal, compute_proposal_hash, thaw
from yt_mcp.services.proposal_store import ProposalStore


class PersistentProposalStore(ProposalStore):
    def __init__(self, path):
        super().__init__()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self._tx() as db:
            db.execute("CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, user_ns TEXT NOT NULL, payload TEXT NOT NULL, claimed INTEGER NOT NULL DEFAULT 0)")
        self.purge_expired()
        if os.name == "posix":
            os.chmod(self.path.parent, 0o700)
            os.chmod(self.path, 0o600)

    @contextmanager
    def _tx(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=10)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def purge_expired(self, now=None):
        """Discard unused expired plans; retain completed receipts 30 days.

        Never remove unresolved or claimed writes automatically.
        """
        now = now or datetime.now(timezone.utc)
        with self._tx() as db:
            db.execute("PRAGMA secure_delete=ON")
            for pid, payload, claimed in db.execute("SELECT id,payload,claimed FROM proposals").fetchall():
                p = Proposal.model_validate_json(payload)
                if (not claimed and p.status in ("proposed", "expired") and not p.playlist_id and p.is_expired(now)) or (p.status == "created" and p.expires_at + timedelta(days=30) < now):
                    db.execute("DELETE FROM proposals WHERE id=?", (pid,))

    def forget_reconciled(self, proposal_id, user_ns, now=None):
        """Local maintenance only, after operator inspection and shutdown of MCP servers.

        Never available as an MCP tool. Delete only an old unresolved write;
        replaying its identifier will subsequently fail as missing.
        """
        now = now or datetime.now(timezone.utc)
        with self._tx() as db:
            row = db.execute("SELECT payload,claimed FROM proposals WHERE id=? AND user_ns=?", (proposal_id, user_ns)).fetchone()
            if not row:
                return False
            p = Proposal.model_validate_json(row[0])
            if p.status == "created" or (not row[1] and p.status != "partially_created") or p.expires_at + timedelta(days=1) > now:
                raise ValueError("Only an unresolved write older than expiry plus 24 hours can be forgotten.")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("DELETE FROM proposals WHERE id=? AND user_ns=?", (proposal_id, user_ns))
            return True

    def save(self, proposal):
        self.purge_expired()
        frozen = proposal.model_copy(deep=True)
        with self._tx() as db:
            db.execute("INSERT INTO proposals(id,user_ns,payload) VALUES(?,?,?)", (frozen.id, frozen.user_ns, frozen.model_dump_json()))

    def get(self, proposal_id, user_ns):
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            return None
        if not isinstance(user_ns, str) or not user_ns.strip():
            return None
        self.purge_expired()
        with self._tx() as db:
            row = db.execute("SELECT payload FROM proposals WHERE id=? AND user_ns=?", (proposal_id, user_ns)).fetchone()
            return Proposal.model_validate_json(row[0]).model_copy(deep=True) if row else None

    @staticmethod
    def _validate(p, token, now=None, allow_created=False, require_token=False):
        if not p:
            raise ValueError("PROPOSAL_INVALID: Proposal does not exist or access denied.")
        expected = compute_proposal_hash(p.user_ns, thaw(p.constraints), [v["id"] for v in thaw(p.videos)])
        if expected != p.content_hash:
            raise ValueError("PROPOSAL_INVALID: Proposal integrity mismatch.")
        if require_token and (not isinstance(token, str) or not token.strip()):
            raise ValueError("PROPOSAL_INVALID: Missing or empty confirmation token.")
        if token is not None and token != expected:
            raise ValueError("PROPOSAL_INVALID: Confirmation token mismatch.")
        if p.status == "created" and allow_created:
            return p.model_copy(deep=True)
        if p.status not in ("proposed", "confirmed", "partially_created") or p.is_expired(now):
            raise ValueError("PROPOSAL_INVALID: Proposal is expired or has invalid status.")
        return p.model_copy(deep=True)

    def get_and_validate(self, proposal_id, user_ns, confirmation_token=None, now=None, allow_created=False, require_token=False):
        return self._validate(self.get(proposal_id, user_ns), confirmation_token, now, allow_created, require_token=require_token)

    def ensure_claim_available(self, proposal_id, user_ns):
        with self._tx() as db:
            row = db.execute("SELECT payload,claimed FROM proposals WHERE id=? AND user_ns=?", (proposal_id, user_ns)).fetchone()
            if row:
                status = Proposal.model_validate_json(row[0]).status
                if (row[1] or status == "partially_created") and status != "created":
                    raise ValueError("PROPOSAL_INVALID: A write is in progress or has an uncertain outcome. Inspect the actual YouTube account before starting a new proposal.")

    def claim_write(self, proposal_id, user_ns, confirmation_token, now=None):
        with self._tx() as db:
            row = db.execute("SELECT payload,claimed FROM proposals WHERE id=? AND user_ns=?", (proposal_id, user_ns)).fetchone()
            p = self._validate(Proposal.model_validate_json(row[0]) if row else None, confirmation_token, now=now, allow_created=True, require_token=True)
            if p.status == "created":
                return False
            if row[1] or p.status == "partially_created" or p.playlist_creation_unknown:
                raise ValueError("PROPOSAL_INVALID: Write already in progress or outcome uncertain; reconcile manually.")
            db.execute("UPDATE proposals SET claimed=1 WHERE id=?", (proposal_id,))
            return True

    def release_write(self, proposal_id):
        with self._tx() as db:
            db.execute("UPDATE proposals SET claimed=0 WHERE id=?", (proposal_id,))

    def update_status(self, proposal_id, new_status):
        with self._tx() as db:
            row = db.execute("SELECT payload FROM proposals WHERE id=?", (proposal_id,)).fetchone()
            if not row:
                raise ValueError("PROPOSAL_INVALID: Proposal missing.")
            current = Proposal.model_validate_json(row[0])
            if current.status != new_status and not current.can_transition_to(new_status):
                raise ValueError(f"PROPOSAL_INVALID: Illegal status transition {current.status!r} -> {new_status!r}.")
            updated = current.model_copy(update={"status": new_status}, deep=True)
            db.execute("UPDATE proposals SET payload=? WHERE id=?", (updated.model_dump_json(), proposal_id))
            return updated.model_copy(deep=True)

    def record_progress(self, proposal_id, playlist_id, playlist_url, created_items, failed_items, final_status, **outcomes):
        with self._tx() as db:
            row = db.execute("SELECT payload FROM proposals WHERE id=?", (proposal_id,)).fetchone()
            if not row:
                raise ValueError("PROPOSAL_INVALID: Proposal missing.")
            current = Proposal.model_validate_json(row[0])
            if current.status != final_status and not current.can_transition_to(final_status):
                raise ValueError(f"PROPOSAL_INVALID: Illegal status transition {current.status!r} -> {final_status!r}.")
            updated = current.model_copy(
                update={
                    "playlist_id": playlist_id,
                    "playlist_url": playlist_url,
                    "created_items": list(created_items),
                    "failed_items": list(failed_items),
                    "status": final_status,
                    **outcomes,
                },
                deep=True,
            )
            db.execute("UPDATE proposals SET payload=? WHERE id=?", (updated.model_dump_json(), proposal_id))
            return updated.model_copy(deep=True)


DEFAULT_PROPOSALS_DB_ENV = "YT_MCP_PROPOSALS_DB"


def default_proposals_db_path() -> Path:
    env_path = os.environ.get(DEFAULT_PROPOSALS_DB_ENV, "").strip()
    if env_path:
        return Path(env_path).expanduser()
    return Path.home() / ".yt_mcp" / "proposals.sqlite3"


def get_proposal_store(db_path: str | Path | None = None) -> PersistentProposalStore:
    """Return a durable SQLite proposal store for application execution and restart recovery."""
    target = Path(db_path).expanduser() if db_path is not None else default_proposals_db_path()
    return PersistentProposalStore(target)
