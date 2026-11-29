"""Quota guard and ledger conforming to SPEC-L0-05 and CON-3."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import threading
from zoneinfo import ZoneInfo
from typing import Any, Dict, List, Optional
from yt_mcp.config import get_config


@dataclass
class Reservation:
    id: str
    user_ns: str
    units: int
    created_at: datetime
    active: bool = True


@dataclass(frozen=True)
class _ReservationState:
    user_ns: str
    units: int
    created_at: datetime


class QuotaGuard:
    """Thread-safe Quota Guard and ledger managing daily quota budget (SPEC-L0-05)."""

    def __init__(
        self,
        daily_budget: int | None = None,
        costs: dict[str, int] | None = None,
    ):
        cfg = get_config()
        self.daily_budget = cfg.quota.daily_budget if daily_budget is None else daily_budget
        self.costs = costs or {
            "list": cfg.quota.costs.list,
            "search": cfg.quota.costs.search,
            "insert": cfg.quota.costs.insert,
        }
        self._lock = threading.Lock()
        self.spent_today: int = 0
        self.by_tool: dict[str, int] = {}
        self.recent_calls: list[dict[str, Any]] = []
        self._reservations: dict[str, _ReservationState] = {}
        self._res_counter: int = 0
        self._day = datetime.now(ZoneInfo("America/Los_Angeles")).date()

    def _reset_day(self):
        day = datetime.now(ZoneInfo("America/Los_Angeles")).date()
        if day != self._day and not self._reservations:
            self._day = day
            self.spent_today = 0
            self.by_tool.clear()
            self.recent_calls.clear()

    @property
    def remaining(self) -> int:
        with self._lock:
            self._reset_day()
            return max(0, self.daily_budget - self.spent_today - sum(r.units for r in self._reservations.values()))

    def estimate(self, plan: list[dict[str, Any]]) -> int:
        """Estimate worst-case quota units for a workflow plan."""
        total = 0

        for item in plan:
            action = item.get("action", "list")
            count = item.get("count", 1)

            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError("Plan count must be a non-negative integer.")

            cost_per = self.costs.get(action, 1)

            if isinstance(cost_per, bool) or not isinstance(cost_per, int) or cost_per < 0:
                raise ValueError("Action cost must be a non-negative integer.")

            total += cost_per * count

        return total

    def reserve(self, user_ns: str, units: int) -> Reservation:
        """Atomically reserve units. Raises RuntimeError if budget insufficient."""
        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            raise ValueError("Reservation units must be a non-negative integer.")

        with self._lock:
            self._reset_day()

            available = (
                self.daily_budget
                - self.spent_today
                - sum(r.units for r in self._reservations.values())
            )

            if units > available:
                raise RuntimeError(
                    f"BUDGET_INSUFFICIENT: Required {units} units "
                    f"exceeds remaining budget {available}."
                )

            self._res_counter += 1
            res_id = (
                f"res_{self._res_counter}_"
                f"{datetime.now(timezone.utc).timestamp()}"
            )

            res = Reservation(
                id=res_id,
                user_ns=user_ns,
                units=units,
                created_at=datetime.now(timezone.utc),
            )

            self._reservations[res_id] = _ReservationState(
                user_ns=res.user_ns,
                units=res.units,
                created_at=res.created_at,
            )
            return res

    def commit(
        self,
        reservation: Reservation,
        actual: int,
        tool_name: str = "unknown",
    ) -> None:
        """Commit actual units spent, record ledger row, and release unused reservation."""

        if isinstance(actual, bool) or not isinstance(actual, int) or actual < 0:
            raise ValueError("Actual quota units must be a non-negative integer.")

        with self._lock:
            stored = self._reservations.get(reservation.id)

            if (
                stored is None
                or not reservation.active
                or reservation.user_ns != stored.user_ns
                or reservation.units != stored.units
                or reservation.created_at != stored.created_at
            ):
                raise ValueError("Inactive, modified, or invalid reservation.")

            if actual > stored.units:
                raise ValueError(
                    f"Actual usage ({actual}) exceeds reserved units "
                    f"({stored.units})."
                )

            reservation.active = False
            del self._reservations[reservation.id]

            self.spent_today += actual
            self.by_tool[tool_name] = (
                self.by_tool.get(tool_name, 0) + actual
            )

            rec = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "tool": tool_name,
                "units": actual,
                "user_ns": stored.user_ns,
            }

            self.recent_calls.append(rec)

            if len(self.recent_calls) > 20:
                self.recent_calls.pop(0)


    def release(self, reservation: Reservation) -> None:
        """Release unused reservation without committing spend."""
        with self._lock:
            stored = self._reservations.get(reservation.id)

            if stored is None:
                return

            if (
                not reservation.active
                or reservation.user_ns != stored.user_ns
                or reservation.units != stored.units
                or reservation.created_at != stored.created_at
            ):
                raise ValueError("Modified or invalid reservation.")

            reservation.active = False
            del self._reservations[reservation.id]

    def status(self, user_ns: str = "anon") -> dict[str, Any]:
        """Return status matching SPEC-L6-09."""
        with self._lock:
            self._reset_day()
            return {
                "budget": self.daily_budget,
                "spent_today": self.spent_today,
                "remaining": max(0, self.daily_budget - self.spent_today - sum(r.units for r in self._reservations.values())),
                "resets_at": "00:00 Pacific Time",
                "by_tool": dict(self.by_tool),
                "recent_calls": [c for c in self.recent_calls if c["user_ns"] == user_ns],
            }
