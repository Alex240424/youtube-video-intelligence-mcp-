from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.planner import plan_playlist_service
from yt_mcp.services.proposal_store import ProposalStore
from yt_mcp.tools.registry import ToolRegistry

RICH_FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "rich"


def _setup():
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = ProposalStore()
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="review_fix_user",
    )
    approval = Mock(return_value=True)
    registry = ToolRegistry(provider=provider, proposal_store=store, approval=approval)
    args = {
        "proposal_id": plan["proposal_id"],
        "confirmation_token": plan["content_hash"],
    }
    return provider, store, registry, approval, args


def test_registry_dispatch_creates_playlist_and_idempotent_replay():
    provider, store, registry, approval, args = _setup()

    first = registry.dispatch("create_playlist", args, user_ns="review_fix_user")
    first_json = first.model_dump_json()
    assert '"ok":true' in first_json
    assert '"status":"created"' in first_json
    assert approval.call_count == 1

    second = registry.dispatch("create_playlist", args, user_ns="review_fix_user")
    second_json = second.model_dump_json()
    assert '"ok":true' in second_json
    assert '"idempotent":true' in second_json
    assert approval.call_count == 1


def test_definite_pre_creation_failure_allows_retry_and_succeeds():
    provider, store, registry, approval, args = _setup()
    original_create = provider.create_playlist
    attempts = 0

    def flaky_create(*a, **kw):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("RATE_LIMITED: transient quota burst before playlist creation")
        return original_create(*a, **kw)

    provider.create_playlist = flaky_create

    first = registry.dispatch("create_playlist", args, user_ns="review_fix_user")
    first_json = first.model_dump_json()
    assert '"ok":false' in first_json
    assert '"retryable":true' in first_json
    assert '"status":"pre_creation_failed"' in first_json
    persisted_after_fail = store.get(args["proposal_id"], "review_fix_user")
    assert persisted_after_fail is not None
    assert persisted_after_fail.status == "pre_creation_failed"
    assert persisted_after_fail.playlist_creation_unknown is False

    second = registry.dispatch("create_playlist", args, user_ns="review_fix_user")
    second_json = second.model_dump_json()
    assert '"ok":true' in second_json
    assert '"status":"created"' in second_json
    assert attempts == 2
    persisted_after_retry = store.get(args["proposal_id"], "review_fix_user")
    assert persisted_after_retry is not None
    assert persisted_after_retry.status == "created"


def test_uncertain_creation_or_partial_write_remains_blocked():
    provider, store, registry, approval, args = _setup()

    def ambiguous_create(*a, **kw):
        raise RuntimeError("Network timeout; creation outcome unknown")

    provider.create_playlist = ambiguous_create

    first = registry.dispatch("create_playlist", args, user_ns="review_fix_user")
    first_json = first.model_dump_json()
    assert '"ok":false' in first_json
    assert '"retryable":false' in first_json
    assert '"status":"partially_created"' in first_json

    second = registry.dispatch("create_playlist", args, user_ns="review_fix_user")
    assert '"PROPOSAL_INVALID"' in second.model_dump_json()


def test_persistent_store_releases_claim_on_definite_pre_creation_failure_and_allows_retry(tmp_path):
    from yt_mcp.services.persistent_proposals import PersistentProposalStore

    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = PersistentProposalStore(path=tmp_path / "proposals.sqlite")
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="persist_review_user",
    )
    approval = Mock(return_value=True)
    registry = ToolRegistry(provider=provider, proposal_store=store, approval=approval)
    args = {
        "proposal_id": plan["proposal_id"],
        "confirmation_token": plan["content_hash"],
    }

    original_create = provider.create_playlist
    attempts = 0

    def flaky_create(*a, **kw):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("RATE_LIMITED: transient quota burst before playlist creation")
        return original_create(*a, **kw)

    provider.create_playlist = flaky_create

    first = registry.dispatch("create_playlist", args, user_ns="persist_review_user")
    first_json = first.model_dump_json()
    assert '"ok":false' in first_json
    assert '"retryable":true' in first_json
    assert '"status":"pre_creation_failed"' in first_json

    persisted_after_fail = store.get(args["proposal_id"], "persist_review_user")
    assert persisted_after_fail is not None
    assert persisted_after_fail.status == "pre_creation_failed"
    assert persisted_after_fail.playlist_creation_unknown is False

    # SQLite write claim must be released so ensure_claim_available and retry succeed
    store.ensure_claim_available(args["proposal_id"], "persist_review_user")

    second = registry.dispatch("create_playlist", args, user_ns="persist_review_user")
    second_json = second.model_dump_json()
    assert '"ok":true' in second_json
    assert '"status":"created"' in second_json
    assert attempts == 2


def test_persistent_store_retains_claim_on_uncertain_creation_failure(tmp_path):
    from yt_mcp.services.persistent_proposals import PersistentProposalStore

    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = PersistentProposalStore(path=tmp_path / "proposals_uncertain.sqlite")
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="persist_uncertain_user",
    )
    approval = Mock(return_value=True)
    registry = ToolRegistry(provider=provider, proposal_store=store, approval=approval)
    args = {
        "proposal_id": plan["proposal_id"],
        "confirmation_token": plan["content_hash"],
    }

    def ambiguous_create(*a, **kw):
        raise RuntimeError("Network timeout; creation outcome unknown")

    provider.create_playlist = ambiguous_create

    first = registry.dispatch("create_playlist", args, user_ns="persist_uncertain_user")
    first_json = first.model_dump_json()
    assert '"ok":false' in first_json
    assert '"retryable":false' in first_json
    assert '"status":"partially_created"' in first_json

    second = registry.dispatch("create_playlist", args, user_ns="persist_uncertain_user")
    assert '"PROPOSAL_INVALID"' in second.model_dump_json()
