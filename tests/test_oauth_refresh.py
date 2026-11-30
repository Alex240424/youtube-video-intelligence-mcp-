import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from yt_mcp.auth.refresh import refresh_access_token
from yt_mcp.auth.token_store import TokenRecord, TokenStore


def create_expired_token(tmp_path, refresh_token="test-refresh-token"):
    secrets_path = tmp_path / "client_secrets.json"
    secrets_path.write_text(
        json.dumps({
            "installed": {
                "client_id": "test-client-id",
                "client" + "_secret": "test-client-secret",
            }
        }),
        encoding="utf-8",
    )

    token = TokenRecord(
        access_token="old-access-token",
        refresh_token=refresh_token,
        scopes=["https://www.googleapis.com/auth/youtube.readonly"],
        issued_at=datetime.now(timezone.utc) - timedelta(hours=2),
        expires_in=3600,
        client_secrets_path=str(secrets_path),
        authorization_id="test-session",
    )

    store = TokenStore(tmp_path / "tokens.json")
    store.save_token("anon", token)

    return token, store


class MockResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self._body = body

    def json(self):
        return self._body


def successful_response(**overrides):
    body = {
        "access_token": "new-access-token",
        "expires_in": 3600,
        "scope": "https://www.googleapis.com/auth/youtube.readonly",
    }
    body.update(overrides)
    return MockResponse(200, body)


def test_successful_refresh_updates_token(tmp_path, monkeypatch):
    token, store = create_expired_token(tmp_path)

    def mock_post(url, **kwargs):
        assert url == "https://oauth2.googleapis.com/token"
        assert kwargs["data"]["grant_type"] == "refresh_token"
        return successful_response()

    monkeypatch.setattr("yt_mcp.auth.refresh.httpx.post", mock_post)

    refreshed = refresh_access_token(token, store)

    assert refreshed.access_token == "new-access-token"
    assert refreshed.refresh_token == "test-refresh-token"
    assert refreshed.session_id() == "test-session"
    assert not refreshed.is_expired()

    saved = store.get_token("anon")
    assert saved == refreshed


def test_refresh_without_refresh_token_is_rejected(tmp_path):
    token, store = create_expired_token(tmp_path, refresh_token=None)

    with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
        refresh_access_token(token, store)


def test_rejected_refresh_request_returns_safe_error(tmp_path, monkeypatch):
    token, store = create_expired_token(tmp_path)

    monkeypatch.setattr(
        "yt_mcp.auth.refresh.httpx.post",
        lambda *args, **kwargs: MockResponse(400, {"error": "invalid_grant"}),
    )

    with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
        refresh_access_token(token, store)


def test_network_failure_returns_safe_error(tmp_path, monkeypatch):
    token, store = create_expired_token(tmp_path)

    def mock_post(*args, **kwargs):
        raise httpx.ConnectError("simulated connection failure")

    monkeypatch.setattr("yt_mcp.auth.refresh.httpx.post", mock_post)

    with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
        refresh_access_token(token, store)


def test_unexpected_scope_expansion_is_rejected(tmp_path, monkeypatch):
    token, store = create_expired_token(tmp_path)

    monkeypatch.setattr(
        "yt_mcp.auth.refresh.httpx.post",
        lambda *args, **kwargs: successful_response(
            scope=(
                "https://www.googleapis.com/auth/youtube.readonly "
                "https://www.googleapis.com/auth/youtube"
            )
        ),
    )

    with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
        refresh_access_token(token, store)


def test_concurrent_authorization_change_is_rejected(tmp_path, monkeypatch):
    token, store = create_expired_token(tmp_path)

    monkeypatch.setattr(
        "yt_mcp.auth.refresh.httpx.post",
        lambda *args, **kwargs: successful_response(),
    )

    monkeypatch.setattr(
        store,
        "save_token_if_unchanged",
        lambda *args, **kwargs: False,
    )

    with pytest.raises(RuntimeError, match="Authorization changed during refresh"):
        refresh_access_token(token, store)


def test_malformed_scope_response_returns_safe_error(tmp_path, monkeypatch):
    token, store = create_expired_token(tmp_path)

    monkeypatch.setattr(
        "yt_mcp.auth.refresh.httpx.post",
        lambda *args, **kwargs: successful_response(scope=123),
    )

    with pytest.raises(RuntimeError, match="AUTH_EXPIRED"):
        refresh_access_token(token, store)
