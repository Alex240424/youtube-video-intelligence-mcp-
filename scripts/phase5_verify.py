"""Recorded-only Phase 5 verification. No live provider or credential access.

Verifies MCP skill resources, source/index/backlinks for new research, and a
scripted five-step product workflow. This is not an AI-client evaluation.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ['YT_PROVIDER'] = 'recorded'
os.environ['YT_CONFIG_PATH'] = str(ROOT / 'config.toml')
os.environ.pop('YT_FIXTURES_DIR', None)
sys.path.insert(0, str(ROOT / 'src'))

from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.server import MCPServer


def main() -> int:
    server = MCPServer(provider=RecordedProvider())
    seq = 0

    def rpc(method, params):
        nonlocal seq
        seq += 1
        response = server.handle_jsonrpc({'jsonrpc': '2.0', 'id': seq,
                                          'method': method, 'params': params})
        assert 'error' not in response, response
        return response['result']

    version = rpc('initialize', {})['serverInfo']['version']
    names = {p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md')}
    listed = {r['uri'] for r in rpc('resources/list', {})['resources']}
    assert len(names) == 5
    for name in sorted(names):
        uri = 'skill://' + name
        assert uri in listed
        data = rpc('resources/read', {'uri': uri})['contents'][0]
        assert data['text'] == (ROOT / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        print(f'PASS MCP resource {uri}')

    vault = ROOT / 'brain'
    index = (vault / 'index.md').read_text(encoding='utf-8')
    research = [p for p in (vault / 'resources').glob('*.md')
                if 'tags: [technical-research, phase5]' in p.read_text(encoding='utf-8')]
    assert len(research) == 10
    for p in research:
        content = p.read_text(encoding='utf-8')
        assert f'[[{p.stem}]]' in index
        assert all(k in content for k in ('**Sources:**', '**Requirement trace:**', 'authors:', 'date:'))
        links = re.findall(r'\[\[([a-zA-Z0-9_-]+)\]\]', content)
        related = [q for q in (vault / 'resources').glob('*.md') if q.stem in links]
        related += [q for q in (vault / 'areas').glob('*.md') if q.stem in links]
        assert any(f'[[{p.stem}]]' in q.read_text(encoding='utf-8') for q in related), p
    print(f'PASS {len(research)} new source/trace/index/backlink checks')

    # Never instantiate LiveProvider. The callback is only a fixture simulation.
    server.registry.approval = lambda _: False
    def call(name, args, expected=True):
        out = json.loads(rpc('tools/call', {'name': name, 'arguments': args})['content'][0]['text'])
        assert out['ok'] == expected, (name, out)
        print(f'PASS {name}: ok={out["ok"]}; simulated credits={out["quota"]["spent"]}')
        return out

    seed = 'synth_vid01'
    call('get_video_details', {'video': seed})
    similar = call('find_similar_videos', {'video': seed})['data']['results']
    assert similar
    p = call('plan_playlist', {'topic': 'quantum', 'total_duration_seconds': 1800,
                                'max_video_seconds': 1200, 'language': 'en',
                                'candidate_video_ids': [seed] + [x['video_id'] for x in similar]})['data']
    assert p['requires_user_confirmation']
    assert all(v['met'] for v in p['constraint_report'].values())
    args = {'proposal_id': p['proposal_id'], 'confirmation_token': p['content_hash']}
    print('STOP: proposal presented; fixture simulates no approval first')
    denied = call('create_playlist', args, expected=False)
    assert denied['quota']['spent'] == 0
    print('Fixture-only simulated independent approval; never a live account action')
    server.registry.approval = lambda _: True
    created = call('create_playlist', args)['data']
    analysis = call('analyze_playlist', {'playlist_id': created['playlist_id']})['data']
    assert analysis['video_count'] == len(p['videos'])
    assert analysis['total_duration_seconds'] == p['total_seconds']
    replay = call('create_playlist', args)
    assert replay['data']['idempotent'] and replay['quota']['spent'] == 0
    print(f'PASS closing analytics: {analysis["video_count"]} videos, '
          f'{analysis["total_duration_seconds"]} seconds, {analysis["channels_represented"]} channels')
    print(f'Phase 5 scripted checks passed (server {version}); zero live API requests.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
