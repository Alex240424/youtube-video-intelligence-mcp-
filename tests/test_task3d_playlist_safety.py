from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import threading
import time
from unittest.mock import patch
import pytest

from yt_mcp.models.proposal import compute_proposal_hash, thaw
from yt_mcp.providers.fake import FakeProvider
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.persistent_proposals import PersistentProposalStore, get_proposal_store
from yt_mcp.services.planner import create_playlist_service, plan_playlist_service
from yt_mcp.services.playlist_analysis import analyze_playlist_service
from yt_mcp.services.proposal_store import ProposalStore


RICH_FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "rich"


def test_ordered_video_ids_change_hash_and_detect_tampering():
    constraints = {"topic": "quantum", "total_duration_seconds": 1800, "max_video_seconds": 1200}
    h1 = compute_proposal_hash("u1", constraints, ["v1", "v2"])
    h2 = compute_proposal_hash("u1", constraints, ["v2", "v1"])
    assert h1 != h2

    store = ProposalStore()
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="u1",
    )
    stored = store.get(plan["proposal_id"], "u1")
    assert stored is not None
    with pytest.raises(Exception):
        _ = stored.constraints["topic"] = "mutated"
    with pytest.raises(Exception):
        _ = stored.videos.append({"id": "extra"})

    object.__setattr__(stored, "content_hash", "0" * 64)
    store._store[stored.id] = stored
    with pytest.raises(ValueError, match="PROPOSAL_INVALID"):
        store.get_and_validate(plan["proposal_id"], "u1", confirmation_token=h1)


def test_exact_confirmation_token_local_approval_and_expiry():
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = ProposalStore()
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="u1",
    )

    for bad_token in ("", "   ", "wrong-token"):
        with pytest.raises(ValueError):
            create_playlist_service(
                provider=provider,
                proposal_store=store,
                proposal_id=plan["proposal_id"],
                confirmation_token=bad_token,
                user_ns="u1",
                write_scope_present=True,
            )

    with patch("yt_mcp.services.planner.local_approval", return_value=False):
        with pytest.raises(ValueError, match="APPROVAL_DENIED"):
            create_playlist_service(
                provider=provider,
                proposal_store=store,
                proposal_id=plan["proposal_id"],
                confirmation_token=plan["content_hash"],
                user_ns="u1",
                write_scope_present=True,
            )

    with patch("yt_mcp.services.planner.local_approval", return_value=True):
        with pytest.raises(ValueError, match="expired"):
            create_playlist_service(
                provider=provider,
                proposal_store=store,
                proposal_id=plan["proposal_id"],
                confirmation_token=plan["content_hash"],
                user_ns="u1",
                write_scope_present=True,
                now=datetime.now(timezone.utc) + timedelta(hours=2),
            )


def test_user_namespace_ownership_enforced():
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = ProposalStore()
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="owner_a",
    )
    assert store.get(plan["proposal_id"], "owner_b") is None
    with pytest.raises(ValueError, match="PROPOSAL_INVALID"):
        create_playlist_service(
            provider=provider,
            proposal_store=store,
            proposal_id=plan["proposal_id"],
            confirmation_token=plan["content_hash"],
            user_ns="owner_b",
            write_scope_present=True,
        )


def test_concurrent_write_protection():
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = ProposalStore()
    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="u1",
    )

    entered = threading.Event()
    release_gate = threading.Event()
    errors: list[BaseException] = []
    results: list[dict] = []

    orig_create_playlist = provider.create_playlist

    def slow_create_playlist(*args, **kwargs):
        entered.set()
        release_gate.wait(timeout=3)
        return orig_create_playlist(*args, **kwargs)

    provider.create_playlist = slow_create_playlist  # type: ignore[method-assign]

    def worker_first():
        try:
            res, _ = create_playlist_service(
                provider=provider,
                proposal_store=store,
                proposal_id=plan["proposal_id"],
                confirmation_token=plan["content_hash"],
                user_ns="u1",
                write_scope_present=True,
            )
            results.append(res)
        except BaseException as exc:
            errors.append(exc)

    with patch("yt_mcp.services.planner.local_approval", return_value=True):
        t1 = threading.Thread(target=worker_first)
        t1.start()
        if not entered.wait(timeout=2):
            release_gate.set()
            t1.join(timeout=2)
            raise AssertionError(f"Worker never entered create_playlist; errors={errors!r}")
        time.sleep(0.05)

        with pytest.raises(ValueError, match="Write already in progress|Previous write requires manual reconciliation"):
            create_playlist_service(
                provider=provider,
                proposal_store=store,
                proposal_id=plan["proposal_id"],
                confirmation_token=plan["content_hash"],
                user_ns="u1",
                write_scope_present=True,
            )

        release_gate.set()
        t1.join(timeout=3)

    assert not errors, f"Unexpected worker errors: {errors!r}"
    assert len(results) == 1 and results[0]["status"] == "created"


def test_partial_write_recovery_and_restart_idempotency(tmp_path):
    db_path = tmp_path / "proposals.sqlite3"
    provider = RecordedProvider(RICH_FIXTURE_DIR)
    store = PersistentProposalStore(db_path)

    plan, _ = plan_playlist_service(
        provider=provider,
        proposal_store=store,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="u1",
    )
    assert thaw(store.get(plan["proposal_id"], "u1").videos)[0]["id"] == "synth_vid14"

    call_count = {"n": 0}
    orig_add = provider.add_playlist_item

    def failing_second_add(playlist_id: str, video_id: str):
        call_count["n"] += 1
        if call_count["n"] == 2:
            raise RuntimeError("QUOTA_EXCEEDED: Simulated quota exhaustion on second item")
        return orig_add(playlist_id=playlist_id, video_id=video_id)

    provider.add_playlist_item = failing_second_add  # type: ignore[method-assign]

    with patch("yt_mcp.services.planner.local_approval", return_value=True):
        partial_res, _ = create_playlist_service(
            provider=provider,
            proposal_store=store,
            proposal_id=plan["proposal_id"],
            confirmation_token=plan["content_hash"],
            user_ns="u1",
            write_scope_present=True,
        )

    assert partial_res["status"] == "partially_created"
    assert partial_res["created_items"] == ["synth_vid14"]
    assert len(partial_res["failed_items"]) >= 1
    assert "synth_vid14" not in partial_res["not_attempted_items"]
    assert partial_res["reconciliation_required"] is True

    restarted = PersistentProposalStore(db_path)
    analysis, _ = analyze_playlist_service(
        provider=provider,
        proposal_store=restarted,
        proposal_id=plan["proposal_id"],
        user_ns="u1",
    )
    assert analysis["write_receipt"]["status"] == "partially_created"
    assert analysis["write_receipt"]["created_items"] == ["synth_vid14"]

    with pytest.raises(ValueError, match="reconcile manually|manual reconciliation"):
        create_playlist_service(
            provider=provider,
            proposal_store=restarted,
            proposal_id=plan["proposal_id"],
            confirmation_token=plan["content_hash"],
            user_ns="u1",
            write_scope_present=True,
        )

    full_provider = RecordedProvider(RICH_FIXTURE_DIR)
    full_plan, _ = plan_playlist_service(
        provider=full_provider,
        proposal_store=restarted,
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="u1",
    )
    with patch("yt_mcp.services.planner.local_approval", return_value=True):
        created, _ = create_playlist_service(
            provider=full_provider,
            proposal_store=restarted,
            proposal_id=full_plan["proposal_id"],
            confirmation_token=full_plan["content_hash"],
            user_ns="u1",
            write_scope_present=True,
        )
    assert created["status"] == "created"

    reopened_again = PersistentProposalStore(db_path)
    with patch("yt_mcp.services.planner.local_approval", side_effect=AssertionError("Must not re-prompt")), patch.object(
        full_provider, "create_playlist", side_effect=AssertionError("Must not create duplicate playlist")
    ):
        replay, _ = create_playlist_service(
            provider=full_provider,
            proposal_store=reopened_again,
            proposal_id=full_plan["proposal_id"],
            confirmation_token=full_plan["content_hash"],
            user_ns="u1",
            write_scope_present=True,
        )
    assert replay["idempotent"] is True
    assert replay["playlist_id"] == created["playlist_id"]


def test_planner_and_analysis_input_validation():
    provider = FakeProvider()
    store = ProposalStore()
    with pytest.raises(ValueError, match="INVALID_INPUT"):
        plan_playlist_service(provider=provider, proposal_store=store, topic="  ", total_duration_seconds=600, max_video_seconds=300)
    with pytest.raises(ValueError, match="INVALID_INPUT"):
        plan_playlist_service(provider=provider, proposal_store=store, topic="python", total_duration_seconds=0, max_video_seconds=300)
    with pytest.raises(ValueError, match="INVALID_INPUT"):
        analyze_playlist_service(provider=provider, proposal_store=store)


def test_factory_backed_service_restart_recovery(tmp_path, monkeypatch):
    db_file = tmp_path / "app_proposals.sqlite3"
    monkeypatch.setenv("YT_MCP_PROPOSALS_DB", str(db_file))
    provider = RecordedProvider(RICH_FIXTURE_DIR)

    plan, _ = plan_playlist_service(
        provider,
        get_proposal_store(),
        topic="quantum",
        total_duration_seconds=1800,
        max_video_seconds=1200,
        language="en",
        user_ns="u_restart",
    )

    with patch("yt_mcp.services.planner.local_approval", return_value=True):
        res1, _ = create_playlist_service(
            provider,
            get_proposal_store(),
            proposal_id=plan["proposal_id"],
            confirmation_token=plan["content_hash"],
            user_ns="u_restart",
            write_scope_present=True,
        )
    assert res1["status"] == "created"

    with patch("yt_mcp.services.planner.local_approval", return_value=True):
        res2, _ = create_playlist_service(
            provider,
            get_proposal_store(),
            proposal_id=plan["proposal_id"],
            confirmation_token=plan["content_hash"],
            user_ns="u_restart",
            write_scope_present=True,
        )
    assert res2["status"] == "created"
    assert res2.get("idempotent") is True
    assert res2["playlist_id"] == res1["playlist_id"]
