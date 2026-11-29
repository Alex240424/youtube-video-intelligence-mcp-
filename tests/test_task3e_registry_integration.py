
from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.planner import plan_playlist_service
from yt_mcp.services.proposal_store import ProposalStore
from yt_mcp.tools.registry import ToolRegistry


RICH_FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "rich"


def make_registry_and_proposal():
    """Create a real proposal and a registry sharing the same store."""
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = ProposalStore()

    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="task3e_user",
    )

    approval = Mock(return_value=True)

    registry = ToolRegistry(
        provider=provider,
        proposal_store=store,
        approval=approval,
    )

    arguments = {
        "proposal_id": plan["proposal_id"],
        "confirmation_token": plan["content_hash"],
    }

    return provider, store, registry, approval, arguments


def response_json(response):
    """Serialize a ToolResponse for assertions without depending on its layout."""
    return response.model_dump_json()


def test_registry_dispatch_approves_once_and_reaches_provider():
    provider, store, registry, approval, arguments = make_registry_and_proposal()

    original_create = provider.create_playlist
    original_add = provider.add_playlist_item

    provider_calls = {
        "create_playlist": 0,
        "add_playlist_item": 0,
    }

    def tracked_create(*args, **kwargs):
        provider_calls["create_playlist"] += 1
        return original_create(*args, **kwargs)

    def tracked_add(*args, **kwargs):
        provider_calls["add_playlist_item"] += 1
        return original_add(*args, **kwargs)

    provider.create_playlist = tracked_create
    provider.add_playlist_item = tracked_add

    with patch.object(
        store,
        "release_write",
        wraps=store.release_write,
    ) as release_spy:
        response = registry.dispatch(
            "create_playlist",
            arguments,
            user_ns="task3e_user",
        )

    result = response_json(response)

    assert '"status":"created"' in result
    assert approval.call_count == 1
    assert provider_calls["create_playlist"] == 1
    assert provider_calls["add_playlist_item"] >= 1
    release_spy.assert_called_once_with(arguments["proposal_id"])


def test_registry_dispatch_idempotent_replay_does_not_write_twice():
    provider, store, registry, approval, arguments = make_registry_and_proposal()

    original_create = provider.create_playlist
    create_calls = 0

    def tracked_create(*args, **kwargs):
        nonlocal create_calls
        create_calls += 1
        return original_create(*args, **kwargs)

    provider.create_playlist = tracked_create

    first = registry.dispatch(
        "create_playlist",
        arguments,
        user_ns="task3e_user",
    )

    assert '"status":"created"' in response_json(first)
    assert create_calls == 1
    assert approval.call_count == 1

    second = registry.dispatch(
        "create_playlist",
        arguments,
        user_ns="task3e_user",
    )

    second_result = response_json(second)

    assert '"idempotent":true' in second_result
    assert create_calls == 1
    assert approval.call_count == 1


def test_registry_dispatch_releases_claim_after_safe_completion():
    provider, store, registry, approval, arguments = make_registry_and_proposal()

    with patch.object(
        store,
        "release_write",
        wraps=store.release_write,
    ) as release_spy:
        response = registry.dispatch(
            "create_playlist",
            arguments,
            user_ns="task3e_user",
        )

    assert '"status":"created"' in response_json(response)
    release_spy.assert_called_once_with(arguments["proposal_id"])

    # A completed proposal must remain safely readable and replayable.
    proposal = store.get(arguments["proposal_id"], "task3e_user")
    assert proposal is not None
    assert proposal.status == "created"


def test_registry_dispatch_uncertain_playlist_creation_retains_claim():
    provider, store, registry, approval, arguments = make_registry_and_proposal()

    def uncertain_create(*args, **kwargs):
        raise RuntimeError("Network connection lost; write outcome unknown.")

    provider.create_playlist = uncertain_create

    with patch.object(
        store,
        "release_write",
        wraps=store.release_write,
    ) as release_spy:
        response = registry.dispatch(
            "create_playlist",
            arguments,
            user_ns="task3e_user",
        )

    result = response_json(response)

    assert "partially_created" in result
    assert "reconciliation_required" in result
    assert approval.call_count == 1

    # An uncertain write must not release its claim.
    release_spy.assert_not_called()

    # The store must reject another attempt until manual reconciliation.
    with pytest.raises(ValueError, match="PROPOSAL_INVALID"):
        store.ensure_claim_available(
            arguments["proposal_id"],
            "task3e_user",
        )

    # A second registry dispatch must also be blocked.
    replay = registry.dispatch(
        "create_playlist",
        arguments,
        user_ns="task3e_user",
    )

    assert "PROPOSAL_INVALID" in response_json(replay)
    assert approval.call_count == 1
