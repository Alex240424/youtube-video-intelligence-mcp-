
import threading

import pytest

from youtube_mcp.models import DomainError, QuotaCostConfig
from youtube_mcp.quota_guard import QuotaGuard


def test_reservation_prevents_budget_overcommitment():
    guard = QuotaGuard(
        daily_budget=100,
        costs=QuotaCostConfig(videos_list=80),
    )

    reservation = guard.reserve_budget({"videos_list": 1})

    with pytest.raises(DomainError):
        guard.reserve_budget({"videos_list": 1})

    assert guard.remaining_units == 20

    guard.release_reservation(reservation)
    assert guard.remaining_units == 100


def test_record_spend_consumes_reserved_quota():
    guard = QuotaGuard(
        daily_budget=100,
        costs=QuotaCostConfig(videos_list=40),
    )

    reservation = guard.reserve_budget({"videos_list": 2})
    assert guard.remaining_units == 20

    guard.record_spend("videos_list", 1, reservation_id=reservation)

    assert guard.spent_units == 40
    assert guard.remaining_units == 20

    released = guard.release_reservation(reservation)

    assert released == 40
    assert guard.remaining_units == 60


def test_concurrent_reservations_cannot_exceed_budget():
    guard = QuotaGuard(
        daily_budget=100,
        costs=QuotaCostConfig(videos_list=80),
    )

    barrier = threading.Barrier(2)
    successes = []
    failures = []

    def reserve():
        barrier.wait()
        try:
            reservation = guard.reserve_budget({"videos_list": 1})
            successes.append(reservation)
        except DomainError:
            failures.append("quota_exceeded")

    threads = [
        threading.Thread(target=reserve),
        threading.Thread(target=reserve),
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join()

    assert len(successes) == 1
    assert len(failures) == 1
    assert guard.remaining_units == 20

    guard.release_reservation(successes[0])
    assert guard.remaining_units == 100


def test_unknown_reservation_cannot_be_used_or_released():
    guard = QuotaGuard(daily_budget=100)

    with pytest.raises(ValueError):
        guard.record_spend("videos_list", reservation_id="invalid")

    assert guard.release_reservation("invalid") == 0
