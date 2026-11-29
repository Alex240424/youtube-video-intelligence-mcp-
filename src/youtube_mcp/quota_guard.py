"""Quota Guard, Ledger, and Pre-call Estimator (Task T-16, NFR-QUO-1..5, TQ-6)."""

from __future__ import annotations

import threading
from typing import Any, Dict, List, Optional

from youtube_mcp.models import DomainError, ErrorCode, QuotaCostConfig, QuotaStatus


class QuotaGuard:
    """Manages quota budget, pre-flight estimation, and real-time ledgering."""

    def __init__(
        self,
        daily_budget: int = 10000,
        spent: int = 0,
        costs: Optional[QuotaCostConfig] = None,
    ):
        self.daily_budget = daily_budget
        self._spent_units = spent
        self.costs = costs or QuotaCostConfig()
        self._lock = threading.Lock()
        self._ledger: List[Dict[str, Any]] = []

    @property
    def spent_units(self) -> int:
        with self._lock:
            return self._spent_units

    @property
    def remaining_units(self) -> int:
        with self._lock:
            return max(0, self.daily_budget - self._spent_units)

    def get_method_cost(self, method_name: str) -> int:
        """Retrieve unit cost for a method name."""
        if method_name == "cache_hit":
            return 0
        attr = method_name.replace(".", "_")
        return getattr(self.costs, attr, 1)

    def estimate_cost(self, call_plan: Dict[str, int]) -> int:
        """Compute the total estimated quota units for a planned set of API calls."""
        total = 0
        for method, count in call_plan.items():
            cost_per_call = self.get_method_cost(method)
            total += cost_per_call * count
        return total

    def check_budget(self, call_plan: Dict[str, int]) -> int:
        """Verify if planned workflow can execute within remaining budget (TQ-6).

        Raises:
            DomainError(QUOTA_BUDGET_EXCEEDED): If estimated cost > remaining budget.
        """
        estimated = self.estimate_cost(call_plan)
        with self._lock:
            remaining = max(0, self.daily_budget - self._spent_units)
            if estimated > remaining:
                raise DomainError(
                    code=ErrorCode.QUOTA_BUDGET_EXCEEDED,
                    message=(
                        f"Workflow estimated quota cost ({estimated} units) exceeds "
                        f"remaining daily budget ({remaining} units)."
                    ),
                    retryable=False,
                    details={
                        "estimated_units": estimated,
                        "remaining_units": remaining,
                        "daily_budget": self.daily_budget,
                    },
                )
        return estimated

    def record_spend(self, method_name: str, count: int = 1) -> int:
        """Record an executed API call in the quota ledger."""
        unit_cost = self.get_method_cost(method_name)
        total_units = unit_cost * count

        with self._lock:
            self._spent_units += total_units
            self._ledger.append({
                "method": method_name,
                "count": count,
                "unit_cost": unit_cost,
                "total_units": total_units,
                "running_spent": self._spent_units,
            })
        return total_units

    def get_status(self, estimated_next: int = 0) -> QuotaStatus:
        """Return standardized quota status snapshot."""
        with self._lock:
            return QuotaStatus(
                daily_budget=self.daily_budget,
                spent_units=self._spent_units,
                estimated_units=estimated_next,
                remaining_units=max(0, self.daily_budget - self._spent_units),
            )
