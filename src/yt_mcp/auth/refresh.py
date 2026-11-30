"""Refresh an expired local OAuth token using Google's fixed HTTPS endpoint.

Never sends tokens to a URI supplied by video metadata or the model. No raw
HTTP errors, credential data or OAuth URLs are returned to the MCP client.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import httpx
from yt_mcp.auth.token_store import TokenRecord, TokenStore


def refresh_access_token(record: TokenRecord, store: TokenStore | None = None) -> TokenRecord:
    store = store or TokenStore()
    # An explicit reauthorization in another process must not silently switch accounts.
    disk_record = store.get_token('anon')
    if not disk_record or (disk_record.session_id() != record.session_id() or set(disk_record.scopes) != set(record.scopes)):
        raise RuntimeError('AUTH_EXPIRED: Authorization changed. Restart the server.')
    if disk_record and not disk_record.is_expired():
        return disk_record
    if not disk_record.refresh_token:
        raise RuntimeError('AUTH_EXPIRED: No refresh token is available. Re-authorise the account.')
    path = disk_record.client_secrets_path or os.environ.get('YT_OAUTH_CLIENT_SECRETS')
    if not path:
        raise RuntimeError('AUTH_EXPIRED: Re-authorise once to enable automatic refresh.')
    try:
        p = Path(path).expanduser().resolve()
        if p.is_relative_to(Path(__file__).resolve().parents[3]):
            raise ValueError('Credentials must be stored outside repository')
        client = json.loads(p.read_text(encoding='utf-8'))['installed']
        response = httpx.post(
            'https://oauth2.googleapis.com/token',
            data={'client_id': client['client_id'], 'client_secret': client['client_secret'],
                  'refresh_token': disk_record.refresh_token, 'grant_type': 'refresh_token'},
            timeout=15.0, follow_redirects=False,
        )
        if response.status_code != 200:
            raise ValueError('Refresh rejected')
        body = response.json()
        access = body['access_token']
        expires = int(body['expires_in'])
        if not isinstance(access, str) or not access or expires <= 0:
            raise ValueError('Invalid token response')
        scope_value = body.get('scope')
        if scope_value is not None and not isinstance(scope_value, str):
            raise ValueError('Invalid scope in token response')
        scopes = scope_value.split() if scope_value else list(record.scopes)
        if not set(scopes).issubset(set(record.scopes)):
            raise ValueError('Unexpected scope expansion')
        new_record = TokenRecord(access_token=access, refresh_token=body.get('refresh_token') or disk_record.refresh_token,
                                 scopes=scopes, issued_at=datetime.now(timezone.utc), expires_in=expires,
                                 client_secrets_path=str(p), authorization_id=record.session_id())
        if not store.save_token_if_unchanged('anon', disk_record, new_record):
            raise RuntimeError(
                'AUTH_EXPIRED: Authorization changed during refresh. '
                'Restart the server.'
            )
        return new_record
    except (OSError, ValueError, TypeError, KeyError, httpx.HTTPError):
        raise RuntimeError('AUTH_EXPIRED: Automatic refresh failed. Re-authorise the account.') from None
