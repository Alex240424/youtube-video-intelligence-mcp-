"""Explicit local maintenance for a reconciled, expired unresolved write. No API calls."""
import argparse
import hashlib
from pathlib import Path
import sys
from uuid import UUID
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from yt_mcp.auth.token_store import TokenStore
from yt_mcp.services.persistent_proposals import PersistentProposalStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('proposal_id')
    args = parser.parse_args()
    try:
        if str(UUID(args.proposal_id)) != args.proposal_id:
            raise ValueError()
    except ValueError:
        parser.error('Use a canonical proposal UUID.')
    token = TokenStore().get_token('anon')
    if not token:
        print('No local authorization; nothing changed.'); return 1
    ns = hashlib.sha256(token.session_id().encode()).hexdigest()
    path = Path.home() / '.config' / 'yt_mcp' / 'proposals' / (ns+'.sqlite3')
    if not path.is_file():
        print('No proposal store; nothing changed.'); return 1
    if not sys.stdin.isatty():
        print('Interactive local terminal required; nothing changed.'); return 1
    print('Close ALL MCP servers first. Inspect the actual YouTube account and reconcile this write before continuing.')
    print('This forgets only the local receipt. It does not change YouTube or permit replay of the old proposal.')
    if input('Type RECONCILED '+args.proposal_id+' to continue: ').strip() != 'RECONCILED '+args.proposal_id:
        print('Cancelled.'); return 1
    try:
        removed = PersistentProposalStore(path).forget_reconciled(args.proposal_id, 'anon')
    except (ValueError, OSError, RuntimeError):
        print('Receipt is not eligible or local state is unavailable. Nothing forgotten.'); return 1
    print('Reconciled local receipt removed.' if removed else 'Receipt not found; no matching receipt removed.')
    return 0 if removed else 1

if __name__ == '__main__':
    sys.exit(main())
