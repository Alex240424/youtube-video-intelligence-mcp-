import builtins
import json
from datetime import datetime, timezone

import pytest

from yt_mcp.auth.token_store import TokenRecord, TokenStore


def test_missing_token_file_starts_empty(tmp_path):
    path = tmp_path / "tokens.json"

    store = TokenStore(path)

    assert store.get_token("user-1") is None


def test_save_and_reload_token(tmp_path):
    path = tmp_path / "tokens.json"

    token = TokenRecord(
        access_token="test-access-token",
        refresh_token="test-refresh-token",
        scopes=["youtube.readonly"],
        issued_at=datetime.now(timezone.utc),
        expires_in=3600,
    )

    store = TokenStore(path)
    store.save_token("user-1", token)

    reloaded_store = TokenStore(path)
    loaded_token = reloaded_store.get_token("user-1")

    assert loaded_token == token


def test_corrupted_json_is_rejected(tmp_path):
    path = tmp_path / "tokens.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(RuntimeError, match="could not be loaded"):
        TokenStore(path)


def test_invalid_token_record_is_rejected(tmp_path):
    path = tmp_path / "tokens.json"
    path.write_text(
        json.dumps({
            "user-1": {
                "access_token": "test-access-token"
            }
        }),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="could not be loaded"):
        TokenStore(path)


def test_unreadable_token_file_is_rejected(tmp_path, monkeypatch):
    path = tmp_path / "tokens.json"
    path.write_text("{}", encoding="utf-8")

    original_open = builtins.open

    def mocked_open(file, *args, **kwargs):
        if file == path:
            raise PermissionError("Access denied")
        return original_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", mocked_open)

    with pytest.raises(RuntimeError, match="could not be loaded"):
        TokenStore(path)


def test_invalid_record_does_not_leave_partial_tokens(tmp_path):
    path = tmp_path / "tokens.json"
    path.write_text(
        json.dumps({
            "valid-user": {
                "access_token": "valid-token",
                "issued_at": datetime.now(timezone.utc).isoformat(),
                "expires_in": 3600,
            },
            "invalid-user": {
                "access_token": "invalid-token"
            },
        }),
        encoding="utf-8",
    )

    store = TokenStore.__new__(TokenStore)
    store.storage_path = path
    store._tokens = {}

    with pytest.raises(RuntimeError, match="could not be loaded"):
        store._load()

    assert store._tokens == {}
