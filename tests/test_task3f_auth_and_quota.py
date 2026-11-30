from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import logging
from unittest.mock import MagicMock, patch
import pytest

from yt_mcp.auth.refresh import refresh_access_token
from yt_mcp.auth.scope_manager import (
    READ_SCOPE,
    WRITE_SCOPE,
    get_required_scopes_for_tool,
    has_sufficient_scopes,
)
from yt_mcp.auth.token_store import RedactingFilter, TokenRecord, TokenStore
from yt_mcp.services.persistent_quota import PersistentQuotaGuard
from yt_mcp.services.quota_guard import QuotaGuard


def test_scope_manager_tool_requirements_and_hierarchy():
    assert get_required_scopes_for_tool("get_video_details") == []
    assert get_required_scopes_for_tool("recommend_videos") == [READ_SCOPE]
    assert get_required_scopes_for_tool("create_playlist") == [WRITE_SCOPE]
    with pytest.raises(ValueError):
        get_required_scopes_for_tool("nonexistent_tool")

    assert has_sufficient_scopes([], []) is True
    assert has_sufficient_scopes([READ_SCOPE], [READ_SCOPE]) is True
    assert has_sufficient_scopes([WRITE_SCOPE], [READ_SCOPE]) is True
    assert has_sufficient_scopes([WRITE_SCOPE], [WRITE_SCOPE]) is True
    assert has_sufficient_scopes([READ_SCOPE], [WRITE_SCOPE]) is False


def test_token_store_and_redacting_filter(tmp_path):
    store_file = tmp_path / "tokens.json"
    store = TokenStore(storage_path=store_file)

    now = datetime.now(timezone.utc)
    rec = TokenRecord(
        access_token="sample_access_token_value",
        refresh_token="sample_refresh_token_value",
        scopes=[READ_SCOPE],
        issued_at=now - timedelta(minutes=10),
        expires_in=3600,
    )
    assert rec.is_expired(now=now) is False
    assert rec.is_expired(now=now + timedelta(hours=2)) is True
    assert rec.age_days(now=now) >= 0.0

    store.save_token("anon", rec)
    loaded = store.get_token("anon")
    assert loaded is not None
    assert loaded.access_token == "sample_access_token_value"

    updated = TokenRecord(
        access_token="sample_new_access_token_value",
        refresh_token="sample_refresh_token_value",
        scopes=[READ_SCOPE],
        issued_at=now,
        expires_in=3600,
        authorization_id=rec.session_id(),
    )
    assert store.save_token_if_unchanged("anon", rec, updated) is True
    assert store.save_token_if_unchanged("anon", rec, updated) is False

    store.revoke_token("anon")
    assert store.get_token("anon") is None

    flt = RedactingFilter()
    synthetic_access = "ya29." + ("x" * 24)
    record = logging.LogRecord(
        name="yt_mcp.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=f"token={synthetic_access}",
        args=(),
        exc_info=None,
    )
    assert flt.filter(record) is True
    assert synthetic_access not in str(record.msg)
    assert "[REDACTED_SECRET]" in str(record.msg)


def test_refresh_access_token_success_and_error_paths(tmp_path):
    store = TokenStore(storage_path=tmp_path / "tokens.json")
    secrets_file = tmp_path / "client_secret.json"
    secrets_file.write_text(
        json.dumps({"installed": {"client_id": "cid", "client" + "_secret": "sample_client_secret_value"}}),
        encoding="utf-8",
    )

    now = datetime.now(timezone.utc)
    base_rec = TokenRecord(
        access_token="sample_old_token_value",
        refresh_token="sample_ref_token_value",
        scopes=[READ_SCOPE],
        issued_at=now - timedelta(hours=2),
        expires_in=60,
        client_secrets_path=str(secrets_file),
    )
    auth_id = base_rec.session_id()
    active_rec = TokenRecord(
        access_token="sample_old_token_value",
        refresh_token="sample_ref_token_value",
        scopes=[READ_SCOPE],
        issued_at=now - timedelta(hours=2),
        expires_in=60,
        client_secrets_path=str(secrets_file),
        authorization_id=auth_id,
    )
    store.save_token("anon", active_rec)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "access_token": "sample_refreshed_token_value",
        "expires_in": 3600,
        "scope": READ_SCOPE,
    }
    with patch("yt_mcp.auth.refresh.httpx.post", return_value=mock_resp):
        refreshed = refresh_access_token(active_rec, store=store)
    assert refreshed.access_token == "sample_refreshed_token_value"
    assert not refreshed.is_expired()

    store.revoke_token("anon")
    with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
        refresh_access_token(active_rec, store=store)


def test_quota_guard_and_persistent_quota_guard(tmp_path):
    guard = QuotaGuard(daily_budget=100, costs={"list": 1, "search": 100, "insert": 50})
    est = guard.estimate([{"action": "list", "count": 2}])
    assert est == 2

    with pytest.raises(RuntimeError, match="BUDGET_INSUFFICIENT"):
        guard.reserve("u1", 101)

    res = guard.reserve("u1", 20)
    assert res.units == 20
    guard.commit(res, actual=15, tool_name="get_video_details")
    st = guard.status("u1")
    assert st["spent_today"] == 15

    res2 = guard.reserve("u1", 10)
    guard.release(res2)

    db_path = tmp_path / "quota.sqlite3"
    fixed_now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
    pguard = PersistentQuotaGuard(
        path=db_path,
        daily_budget=200,
        costs={"list": 1, "search": 100, "insert": 50},
        clock=lambda: fixed_now,
    )
    pres = pguard.reserve("u1", 30)
    pguard.charge_attempt(pres, units=25, tool="recommend_videos", action="list")
    pguard.commit(pres, actual=25, tool_name="recommend_videos")

    pguard_reopened = PersistentQuotaGuard(
        path=db_path,
        daily_budget=200,
        costs={"list": 1, "search": 100, "insert": 50},
        clock=lambda: fixed_now,
    )
    pst = pguard_reopened.status("u1")
    assert pst["spent_today"] == 25
