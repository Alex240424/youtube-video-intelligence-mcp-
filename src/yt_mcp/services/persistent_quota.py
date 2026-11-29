"""Durable local quota accounting for the canonical live provider.

Reserve before a workflow; durably charge every HTTP attempt before it is sent.
Transactions coordinate multiple local processes. An abandoned reservation is
held until the Pacific day ends (fail closed rather than guessing its usage).
Recorded mode continues to use the in-memory guard.
"""
from __future__ import annotations
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sqlite3
import os
import uuid
from zoneinfo import ZoneInfo
from yt_mcp.config import get_config
from yt_mcp.services.quota_guard import Reservation


class PersistentQuotaGuard:
    def __init__(self, path: Path | str, daily_budget=None, costs=None, clock=None):
        cfg = get_config()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.daily_budget = cfg.quota.daily_budget if daily_budget is None else daily_budget
        self.costs = costs or cfg.quota.costs.model_dump()
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        with self._transaction() as db:
            db.execute('CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, day TEXT NOT NULL, user_ns TEXT NOT NULL, units INTEGER NOT NULL, charged INTEGER NOT NULL DEFAULT 0)')
            db.execute('CREATE TABLE IF NOT EXISTS charges (id INTEGER PRIMARY KEY, day TEXT NOT NULL, timestamp TEXT NOT NULL, tool TEXT NOT NULL, units INTEGER NOT NULL, user_ns TEXT NOT NULL)')
            # Non-destructive migration: pre-v1.2 attempts retain their
            # original weighted cost but have no recorded action class.
            if 'action' not in {r[1] for r in db.execute('PRAGMA table_info(charges)')}:
                db.execute('ALTER TABLE charges ADD COLUMN action TEXT')
            db.execute('CREATE INDEX IF NOT EXISTS charges_day ON charges(day)')
            self._purge(db)
        if os.name == 'posix':
            os.chmod(self.path.parent, 0o700)
            os.chmod(self.path, 0o600)

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _day(self):
        return self._clock().astimezone(ZoneInfo('America/Los_Angeles')).date().isoformat()

    def _purge(self, db):
        day = self._clock().astimezone(ZoneInfo('America/Los_Angeles')).date()
        db.execute('PRAGMA secure_delete=ON')
        db.execute('DELETE FROM charges WHERE day < ?', ((day-timedelta(days=30)).isoformat(),))
        db.execute('DELETE FROM reservations WHERE day < ?', ((day-timedelta(days=30)).isoformat(),))

    def _totals(self, db, day):
        spent = db.execute('SELECT COALESCE(SUM(units),0) FROM charges WHERE day=?', (day,)).fetchone()[0]
        held = db.execute('SELECT COALESCE(SUM(units-charged),0) FROM reservations WHERE day=?', (day,)).fetchone()[0]
        return spent, held

    @property
    def spent_today(self):
        with self._transaction() as db:
            return self._totals(db, self._day())[0]

    @property
    def remaining(self):
        with self._transaction() as db:
            spent, held = self._totals(db, self._day())
            return max(0, self.daily_budget-spent-held)


    def reserve(self, user_ns, units):
        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            raise ValueError("Reservation units must be a non-negative integer.")

        with self._transaction() as db:
            self._purge(db)
            day = self._day()
            spent, held = self._totals(db, day)

            if units > self.daily_budget - spent - held:
                raise RuntimeError(
                    "BUDGET_INSUFFICIENT: Required workflow exceeds "
                    "remaining local daily budget."
                )

            r = Reservation(
                uuid.uuid4().hex,
                user_ns,
                units,
                self._clock()
            )

            db.execute(
                "INSERT INTO reservations(id, day, user_ns, units) "
                "VALUES (?, ?, ?, ?)",
                (r.id, day, user_ns, units)
            )
            return r

    def charge_attempt(self, reservation, units, tool, action=None):
        """Record a conservative attempt charge before network I/O."""

        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            raise ValueError("Attempt units must be a non-negative integer.")

        with self._transaction() as db:
            row = db.execute(
                "SELECT day, user_ns, units, charged "
                "FROM reservations WHERE id=?",
                (reservation.id,)
            ).fetchone()

            if (
                not row
                or not reservation.active
                or row[1] != reservation.user_ns
                or row[2] != reservation.units
                or row[0] != self._day()
                or row[3] + units > row[2]
            ):
                raise RuntimeError(
                    "BUDGET_INSUFFICIENT: Reservation expired, invalid "
                    "or exhausted; start a new request."
                )

            db.execute(
                "UPDATE reservations SET charged=charged+? WHERE id=?",
                (units, reservation.id)
            )

            db.execute(
                "INSERT INTO charges(day,timestamp,tool,units,user_ns,action) "
                "VALUES (?,?,?,?,?,?)",
                (
                    row[0],
                    self._clock().isoformat(),
                    tool,
                    units,
                    row[1],
                    action
                )
            )

    def commit(self, reservation, actual, tool_name="unknown"):
        if isinstance(actual, bool) or not isinstance(actual, int) or actual < 0:
            raise ValueError("Actual units must be a non-negative integer.")

        with self._transaction() as db:
            row = db.execute(
                "SELECT day, user_ns, units, charged "
                "FROM reservations WHERE id=?",
                (reservation.id,)
            ).fetchone()

            if (
                not row
                or not reservation.active
                or row[1] != reservation.user_ns
                or row[2] != reservation.units
            ):
                raise ValueError("Inactive or invalid reservation.")

            if row[0] != self._day():
                raise RuntimeError("Reservation has expired.")

            if actual != row[3]:
                raise RuntimeError(
                    "Quota attempt/commit mismatch; "
                    "reservation held conservatively."
                )

            db.execute(
                "DELETE FROM reservations WHERE id=?",
                (reservation.id,)
            )

        reservation.active = False

    def release(self, reservation):
        with self._transaction() as db:
            row = db.execute(
                "SELECT user_ns, units FROM reservations WHERE id=?",
                (reservation.id,)
            ).fetchone()

            if (
                not row
                or not reservation.active
                or row[0] != reservation.user_ns
                or row[1] != reservation.units
            ):
                raise ValueError("Inactive or invalid reservation.")

            db.execute(
                "DELETE FROM reservations WHERE id=?",
                (reservation.id,)
            )

        reservation.active = False

    def projected_remaining(self, reservation, spent):
        # Durable charges already count as spent, unused part will be released on commit.
        with self._transaction() as db:
            day = self._day()
            total, held = self._totals(db, day)
            row = db.execute('SELECT units,charged FROM reservations WHERE id=? AND day=?', (reservation.id, day)).fetchone() if reservation else None
            return max(0, self.daily_budget-total-held+(row[0]-row[1] if row else 0))

    def status(self, user_ns='anon'):
        with self._transaction() as db:
            self._purge(db)
            day = self._day()
            spent, held = self._totals(db, day)
            by_tool = dict(db.execute('SELECT tool,SUM(units) FROM charges WHERE day=? GROUP BY tool', (day,)))
            rows = list(db.execute('SELECT timestamp,tool,units,user_ns,action FROM charges WHERE day=? AND user_ns=? ORDER BY id DESC LIMIT 20', (day,user_ns)))
            counts = dict(db.execute('SELECT action,COUNT(*) FROM charges WHERE day=? GROUP BY action', (day,)))
            ref = get_config().quota.google_reference
            return {'budget': self.daily_budget, 'spent_today': spent,
                    'remaining': max(0,self.daily_budget-spent-held), 'reserved_units': held,
                    'resets_at': '00:00 Pacific Time', 'by_tool': by_tool,
                    'recent_calls': [dict(zip(('timestamp','tool','units','user_ns','action'),r)) for r in reversed(rows)],
                    'accounting_basis': 'persistent_local_http_attempts',
                     'external_usage_included': False,
                    'quota_units_kind': 'conservative_local_budget_credits',
                    'google_default_quota_reference': ref.model_dump(),
                    'local_classified_http_attempts': {'search_calls': counts.get('search',0),
                        'general_units_estimate': counts.get('list',0)*ref.list + counts.get('insert',0)*ref.insert,
                        'legacy_unclassified_attempts': counts.get(None,0),
                        'complete_for_local_ledger': not counts.get(None,0)},
                    'guard_costs': self.costs,
                    'max_additional_search_attempts_under_local_guard': max(0,self.daily_budget-spent-held)//max(1,self.costs['search'])}
