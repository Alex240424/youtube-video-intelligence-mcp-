"""Credential-session-scoped durable proposals and conservative write claims.

A crash or ambiguous write leaves the claim intact; it must never be replayed
blindly. Complete receipts remain readable and idempotent after a restart.
"""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import os
from datetime import datetime, timezone, timedelta
from yt_mcp.models.proposal import Proposal, compute_proposal_hash
from yt_mcp.services.proposal_store import ProposalStore


class PersistentProposalStore(ProposalStore):
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self._tx() as db:
            db.execute('CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, user_ns TEXT NOT NULL, payload TEXT NOT NULL, claimed INTEGER NOT NULL DEFAULT 0)')
        self.purge_expired()
        if os.name == 'posix':
            os.chmod(self.path.parent, 0o700)
            os.chmod(self.path, 0o600)

    @contextmanager
    def _tx(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=10)
        try:
            db.execute('BEGIN IMMEDIATE')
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
            db.execute('PRAGMA secure_delete=ON')
            for pid, payload, claimed in db.execute('SELECT id,payload,claimed FROM proposals').fetchall():
                p = Proposal.model_validate_json(payload)
                if (not claimed and p.status in ('proposed', 'expired') and not p.playlist_id and p.is_expired(now)) or (p.status == 'created' and p.expires_at + timedelta(days=30) < now):
                    db.execute('DELETE FROM proposals WHERE id=?', (pid,))

    def forget_reconciled(self, proposal_id, user_ns, now=None):
        """Local maintenance only, after operator inspection and shutdown of MCP servers.

        Never available as an MCP tool. Delete only an old unresolved write;
        replaying its identifier will subsequently fail as missing.
        """
        now = now or datetime.now(timezone.utc)
        with self._tx() as db:
            row = db.execute('SELECT payload,claimed FROM proposals WHERE id=? AND user_ns=?', (proposal_id,user_ns)).fetchone()
            if not row:
                return False
            p = Proposal.model_validate_json(row[0])
            if p.status == 'created' or (not row[1] and p.status != 'partially_created') or p.expires_at + timedelta(days=1) > now:
                raise ValueError('Only an unresolved write older than expiry plus 24 hours can be forgotten.')
            db.execute('PRAGMA secure_delete=ON')
            db.execute('DELETE FROM proposals WHERE id=? AND user_ns=?', (proposal_id,user_ns))
            return True

    def save(self, proposal):
        self.purge_expired()
        with self._tx() as db:
            db.execute('INSERT INTO proposals(id,user_ns,payload) VALUES(?,?,?)', (proposal.id, proposal.user_ns, proposal.model_dump_json()))

    def get(self, proposal_id, user_ns):
        self.purge_expired()
        with self._tx() as db:
            row = db.execute('SELECT payload FROM proposals WHERE id=? AND user_ns=?', (proposal_id,user_ns)).fetchone()
            return Proposal.model_validate_json(row[0]) if row else None

    @staticmethod
    def _validate(p, token, now=None, allow_created=False):
        if not p:
            raise ValueError('PROPOSAL_INVALID: Proposal does not exist or access denied.')
        expected = compute_proposal_hash(p.user_ns,p.constraints,[v['id'] for v in p.videos])
        if expected != p.content_hash or (token is not None and token != expected):
            raise ValueError('PROPOSAL_INVALID: Proposal integrity or confirmation token mismatch.')
        if p.status == 'created' and allow_created:
            return p
        if p.status not in ('proposed','partially_created','pre_creation_failed') or p.is_expired(now):
            raise ValueError('PROPOSAL_INVALID: Proposal is expired or has invalid status.')
        return p

    def get_and_validate(self, proposal_id, user_ns, confirmation_token=None, now=None, allow_created=False):
        return self._validate(self.get(proposal_id,user_ns), confirmation_token, now, allow_created)

    def ensure_claim_available(self, proposal_id, user_ns):
        with self._tx() as db:
            row = db.execute('SELECT payload,claimed FROM proposals WHERE id=? AND user_ns=?',(proposal_id,user_ns)).fetchone()
            _p_ensure = Proposal.model_validate_json(row[0]) if row else None
            if row and (row[1] or (_p_ensure is not None and (_p_ensure.status == 'partially_created' or _p_ensure.playlist_creation_unknown))) and (_p_ensure is None or _p_ensure.status != 'created'):
                raise ValueError('PROPOSAL_INVALID: A write is in progress or has an uncertain outcome. Inspect the actual YouTube account before starting a new proposal.')

    def claim_write(self, proposal_id, user_ns, confirmation_token):
        with self._tx() as db:
            row = db.execute('SELECT payload,claimed FROM proposals WHERE id=? AND user_ns=?',(proposal_id,user_ns)).fetchone()
            p = self._validate(Proposal.model_validate_json(row[0]) if row else None, confirmation_token, allow_created=True)
            if p.status == 'created':
                return False
            if row[1] or p.status == 'partially_created' or p.playlist_creation_unknown:
                raise ValueError('PROPOSAL_INVALID: Write already in progress or outcome uncertain; reconcile manually.')
            db.execute('UPDATE proposals SET claimed=1 WHERE id=?',(proposal_id,))
            return True

    def release_write(self, proposal_id):
        with self._tx() as db:
            db.execute('UPDATE proposals SET claimed=0 WHERE id=?',(proposal_id,))

    def update_status(self, proposal_id, new_status):
        return self._update(proposal_id, {'status':new_status})

    def _update(self, proposal_id, fields):
        with self._tx() as db:
            row = db.execute('SELECT payload FROM proposals WHERE id=?',(proposal_id,)).fetchone()
            if not row:
                raise ValueError('PROPOSAL_INVALID: Proposal missing.')
            p = Proposal.model_validate_json(row[0]).model_copy(update=fields,deep=True)
            db.execute('UPDATE proposals SET payload=? WHERE id=?',(p.model_dump_json(),proposal_id))
            return p

    def record_progress(self, proposal_id, playlist_id, playlist_url, created_items, failed_items, final_status, **outcomes):
        return self._update(proposal_id, {'playlist_id':playlist_id,'playlist_url':playlist_url,'created_items':list(created_items),'failed_items':list(failed_items),'status':final_status, **outcomes})
