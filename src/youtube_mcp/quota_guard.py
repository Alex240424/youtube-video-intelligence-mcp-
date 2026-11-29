"""Quota Guard, Ledger, and Pre-call Estimator."""

from __future__ import annotations

import threading
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Dict, Iterator, List, Optional

from youtube_mcp.models import (
    DomainError,
    ErrorCode,
    QuotaCostConfig,
    QuotaStatus,
)


class QuotaGuard:
    """Thread-safe quota accounting with atomic reservations and request charging."""

    def __init__(
        self,
        daily_budget: int = 10000,
        spent: int = 0,
        costs: Optional[QuotaCostConfig] = None,
    ):
        if daily_budget < 0 or spent < 0:
            raise ValueError("Quota budget and spent units cannot be negative.")

        self.daily_budget = daily_budget
        self._spent_units = spent
        self.costs = costs or QuotaCostConfig()
        self._lock = threading.RLock()
        self._ledger: List[Dict[str, Any]] = []
        self._reservations: Dict[str, int] = {}
        self._active_reservation: ContextVar[Optional[str]] = ContextVar(
            f"quota_reservation_{id(self)}",
            default=None,
        )

    @property
    def spent_units(self) -> int:
        with self._lock:
            return self._spent_units

    @property
    def remaining_units(self) -> int:
        with self._lock:
            return self._available_units_locked()

    def get_method_cost(self, method_name: str) -> int:
        if method_name == "cache_hit":
            return 0
        attr = method_name.replace(".", "_")
        return getattr(self.costs, attr, 1)

    def estimate_cost(self, call_plan: Dict[str, int]) -> int:
        total = 0
        for method, count in call_plan.items():
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise ValueError("Call counts must be non-negative integers.")
            total += self.get_method_cost(method) * count
        return total

    def _available_units_locked(self) -> int:
        reserved = sum(self._reservations.values())
        return max(0, self.daily_budget - self._spent_units - reserved)

    def _raise_budget_error_locked(self, estimated: int) -> None:
        remaining = self._available_units_locked()
        raise DomainError(
            code=ErrorCode.QUOTA_BUDGET_EXCEEDED,
            message=(
                f"Quota cost ({estimated} units) exceeds "
                f"remaining daily budget ({remaining} units)."
            ),
            retryable=False,
            details={
                "estimated_units": estimated,
                "remaining_units": remaining,
                "daily_budget": self.daily_budget,
            },
        )

    def _check_budget_locked(self, estimated: int) -> None:
        if estimated > self._available_units_locked():
            self._raise_budget_error_locked(estimated)

    def check_budget(self, call_plan: Dict[str, int]) -> int:
        estimated = self.estimate_cost(call_plan)
        with self._lock:
            self._check_budget_locked(estimated)
        return estimated

    def reserve_budget(self, call_plan: Dict[str, int]) -> str:
        """Atomically reserve the complete estimated workflow budget."""
        estimated = self.estimate_cost(call_plan)
        with self._lock:
            self._check_budget_locked(estimated)
            reservation_id = uuid.uuid4().hex
            self._reservations[reservation_id] = estimated
            return reservation_id

    @contextmanager
    def activate_reservation(self, reservation_id: str) -> Iterator[None]:
        """Make a reservation available to provider requests in this context."""
        with self._lock:
            if reservation_id not in self._reservations:
                raise ValueError("Unknown or released quota reservation.")

        token = self._active_reservation.set(reservation_id)
        try:
            yield
        finally:
            self._active_reservation.reset(token)

    def _append_charge_locked(
        self,
        method_name: str,
        count: int,
        total_units: int,
    ) -> None:
        unit_cost = self.get_method_cost(method_name)
        self._spent_units += total_units
        self._ledger.append({
            "method": method_name,
            "count": count,
            "unit_cost": unit_cost,
            "total_units": total_units,
            "running_spent": self._spent_units,
        })

    def charge_attempt(self, method_name: str) -> int:
        """
        Charge one API attempt atomically before its network request.

        If a workflow reservation is active, consume that reservation.
        Otherwise, check and charge the unreserved budget atomically.
        """
        unit_cost = self.get_method_cost(method_name)
        reservation_id = self._active_reservation.get()

        with self._lock:
            if reservation_id is not None:
                if reservation_id not in self._reservations:
                    raise ValueError("Unknown or released quota reservation.")

                reserved = self._reservations[reservation_id]
                if unit_cost > reserved:
                    raise DomainError(
                        code=ErrorCode.QUOTA_BUDGET_EXCEEDED,
                        message=(
                            f"API attempt '{method_name}' costs {unit_cost} units, "
                            f"but only {reserved} reserved units remain."
                        ),
                        retryable=False,
                        details={
                            "method": method_name,
                            "attempt_units": unit_cost,
                            "reserved_units": reserved,
                        },
                    )

                self._reservations[reservation_id] -= unit_cost
                self._append_charge_locked(method_name, 1, unit_cost)
                return unit_cost

            self._check_budget_locked(unit_cost)
            self._append_charge_locked(method_name, 1, unit_cost)
            return unit_cost

    def record_spend(
        self,
        method_name: str,
        count: int = 1,
        reservation_id: Optional[str] = None,
    ) -> int:
        """Record already-executed usage, optionally consuming a reservation."""
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError("Spend count must be a non-negative integer.")

        unit_cost = self.get_method_cost(method_name)
        total_units = unit_cost * count

        with self._lock:
            if reservation_id is not None:
                if reservation_id not in self._reservations:
                    raise ValueError("Unknown or released quota reservation.")

                reserved = self._reservations[reservation_id]
                if total_units > reserved:
                    raise ValueError(
                        "Recorded quota spend exceeds the reservation."
                    )
                self._reservations[reservation_id] -= total_units
            else:
                self._check_budget_locked(total_units)

            self._append_charge_locked(method_name, count, total_units)

        return total_units

    def release_reservation(self, reservation_id: str) -> int:
        """Release unused quota from a reservation."""
        with self._lock:
            return self._reservations.pop(reservation_id, 0)

    def get_status(self, estimated_next: int = 0) -> QuotaStatus:
        with self._lock:
            return QuotaStatus(
                daily_budget=self.daily_budget,
                spent_units=self._spent_units,
                estimated_units=estimated_next,
                remaining_units=self._available_units_locked(),
            )
