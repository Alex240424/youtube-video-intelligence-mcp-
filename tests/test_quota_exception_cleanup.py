from pathlib import Path

from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.quota_guard import QuotaGuard
from yt_mcp.tools.registry import ToolRegistry


def test_quota_reservation_is_committed_when_handler_raises():
    provider = RecordedProvider(
        Path(__file__).resolve().parent / "fixtures" / "rich"
    )

    quota_guard = QuotaGuard(
        daily_budget=100,
        costs={"list": 10, "search": 20, "insert": 30},
    )

    registry = ToolRegistry(
        provider=provider,
        quota_guard=quota_guard,
    )

    initial_remaining = quota_guard.remaining
    handler_called = False

    def failing_handler(arguments, user_ns):
        nonlocal handler_called
        handler_called = True

        # Simulate partial quota usage before the handler fails.
        registry._spent = 4
        raise RuntimeError("Simulated handler failure")

    registry._handle_get_video_details = failing_handler

    response = registry.dispatch(
        "get_video_details",
        {"video": "dQw4w9WgXcQ"},
        user_ns="quota_cleanup_test",
    )

    assert handler_called
    assert "INTERNAL_ERROR" in response.model_dump_json()

    # The reservation must be removed, and actual usage retained.
    assert registry._reservation is None
    assert quota_guard._reservations == {}
    assert quota_guard.spent_today == 4
    assert quota_guard.remaining == initial_remaining - 4
