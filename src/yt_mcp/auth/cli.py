"""Explicit user-operated desktop OAuth consent. Never callable as an MCP tool."""
import argparse
import uuid
from pathlib import Path
from datetime import datetime, timezone, timedelta
from yt_mcp.auth.scope_manager import READ_SCOPE, WRITE_SCOPE
from yt_mcp.auth.token_store import TokenRecord, TokenStore

def main():
    parser = argparse.ArgumentParser(description='Authorize YouTube in your browser')
    parser.add_argument('--client-secrets', help='Path outside the repository to Google Desktop OAuth client JSON')
    parser.add_argument('--write', action='store_true', help='Request playlist write permission only when needed')
    parser.add_argument('--status', action='store_true', help='Print safe token timestamps without refreshing or exposing secrets')
    parser.add_argument('--manual-browser', action='store_true', help='Print temporary authorization link locally if browser launch fails; do not share it')
    args = parser.parse_args()
    if args.status:
        token = TokenStore().get_token('anon')
        if not token:
            print('No stored authorization.')
            return
        now = datetime.now(timezone.utc)
        expires = token.issued_at + timedelta(seconds=token.expires_in)
        print('Issued at :', token.issued_at.astimezone().isoformat())
        print('Expires at:', expires.astimezone().isoformat())
        print('Current   :', now.astimezone().isoformat())
        print('Status    :', 'EXPIRED' if token.is_expired(now) else 'VALID')
        print('Minutes remaining:', round(max(0,(expires-now).total_seconds())/60,2))
        print('Refresh token available:', bool(token.refresh_token))
        return
    if not args.client_secrets:
        parser.error('--client-secrets is required for authorization, or use --status')
    from google_auth_oauthlib.flow import InstalledAppFlow
    scopes = [WRITE_SCOPE if args.write else READ_SCOPE]
    client_path = Path(args.client_secrets).expanduser().resolve()
    root = Path(__file__).resolve().parents[3]
    if client_path.is_relative_to(root):
        parser.error("Keep the OAuth client JSON outside the repository.")
    # Bind to loopback, wait for a finite period, keep auth URLs private by
    # default. Manual mode is explicit and prints to the local terminal only.
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(client_path), scopes=scopes)
        credentials = flow.run_local_server(port=0, access_type='offline', prompt='consent',
            open_browser=not args.manual_browser, timeout_seconds=300,
            authorization_prompt_message=("Open this temporary URL locally; do not share: {url}" if args.manual_browser else "Authorize this application in the browser window."))
    except KeyboardInterrupt:
        print('Authorization cancelled; existing authorization unchanged.')
        return 1
    except Exception:
        print('Authorization did not complete; existing authorization unchanged. Retry locally if needed.')
        return 1
    now = datetime.now(timezone.utc)
    expiry = credentials.expiry
    if expiry is not None:
        expiry = expiry.replace(tzinfo=expiry.tzinfo or timezone.utc)
    TokenStore().save_token('anon', TokenRecord(access_token=credentials.token, refresh_token=credentials.refresh_token, scopes=list(credentials.granted_scopes or credentials.scopes or []), issued_at=now, expires_in=max(0,int((expiry-now).total_seconds())) if expiry else 3600, client_secrets_path=str(client_path), authorization_id=uuid.uuid4().hex))
    print('Authorization saved outside the project. Restart the server. Automatic refresh will be attempted; re-authorize if Google rejects it.')

if __name__ == '__main__':
    raise SystemExit(main())
