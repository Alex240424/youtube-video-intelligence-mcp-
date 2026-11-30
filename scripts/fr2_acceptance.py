"""One opt-in FR-2 MCP invocation, with compact output and optional full report.

Default is recorded mode. --live is required to use the real API. Only
read-only public metadata is queried; no playlist creation or OAuth setup.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Use the live API and local quota budget')
    parser.add_argument('--channel', required=True, help='Channel ID, URL or handle')
    parser.add_argument('--max-results', type=int, default=5, choices=range(1, 26), metavar='1..25')
    parser.add_argument('--output', type=Path, help='Optional full public-metadata result JSON file')
    args = parser.parse_args()
    if args.output and args.output.exists():
        parser.error("Output file already exists; choose a new filename before running the request")
    env = dict(os.environ, PYTHONPATH=str(ROOT/'src'), YT_CONFIG_PATH=str(ROOT/'config.toml'),
               YT_PROVIDER='live' if args.live else 'recorded')
    env.pop('YT_FIXTURES_DIR', None)
    messages = [
        {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'fr2-acceptance','version':'1.0'}}},
        {'jsonrpc':'2.0','method':'notifications/initialized'},
        {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'find_similar_channels','arguments':{'channel':args.channel,'max_results':args.max_results}}},
    ]
    print('Mode:', env['YT_PROVIDER'], '| One read-only FR-2 request', flush=True)
    try:
        proc = subprocess.run([sys.executable,'-m','yt_mcp.server'], cwd=ROOT, env=env,
            input='\n'.join(json.dumps(x) for x in messages)+'\n',
            capture_output=True, text=True, encoding='utf-8', errors='replace')
        replies = {x.get('id'):x for line in proc.stdout.splitlines() if line.strip() for x in [json.loads(line)]}
        info = replies[1]['result']['serverInfo']
        if proc.returncode or info['version'] != '1.3.1':
            print('Unexpected server version or unsuccessful process exit. Inspect the local configuration.')
            return 1
        result = json.loads(replies[2]['result']['content'][0]['text'])
    except (OSError, KeyError, ValueError, IndexError, TypeError):
        print('Could not read the MCP response. No automatic retry was attempted.')
        return 1
    if args.output:
        try:
            with args.output.open('x', encoding='utf-8') as f:
                json.dump({'serverInfo':info,'provider':env['YT_PROVIDER'],'result':result},f,ensure_ascii=True,indent=2)
                f.write('\n')
            print('Full report:',args.output)
        except OSError:
            print('Could not write report (existing file or invalid path); request was not retried.')
    print('Server version:',info['version'])
    if not result.get('ok'):
        print('Tool error:',json.dumps(result.get('error'),ensure_ascii=True))
        print('Quota:',json.dumps(result.get('quota'),ensure_ascii=True))
        return 1
    data=result['data']; seed=data['seed_profile']; diag=data['discovery_diagnostics']
    print('Seed:',json.dumps(data['seed'],ensure_ascii=True))
    print('Classification:',seed['classification_basis'])
    print('Subjects:',json.dumps(seed['classified_subject_counts'],ensure_ascii=True))
    print('Queries:',json.dumps(data['discovery_queries'],ensure_ascii=True))
    print('Uploads fetched:',seed['uploads_fetched'],'| sampled:',seed['videos_sampled'])
    print('Candidates:',data['candidates_considered'],'| sampled:',diag['channels_independently_sampled'],
          '| qualified:',data['qualified_candidates'],'| returned:',len(data['results']))
    for i,row in enumerate(data['results'],1):
        e=row['profile_evidence']
        print(f'{i}. {json.dumps(row["title"],ensure_ascii=True)} | {row["channel_id"]} | score={row["score"]} | overlap={e["overlap_fraction"]}')
        print('   Subjects:',json.dumps(e['matched_classified_subjects'],ensure_ascii=True))
        print('   Upload examples:',json.dumps(e['matching_upload_examples'][:2],ensure_ascii=True))
    print('Rejections:',json.dumps(diag['rejection_counts'],ensure_ascii=True))
    print('Quota:',json.dumps(result['quota'],ensure_ascii=True))
    if not data['results']:
        print('No qualified results. Inspect the full report; do not infer absence of relevant channels.')
    print('Manual relevance evaluation is required; successful execution alone is not acceptance.')
    return 0


if __name__=='__main__':
    sys.exit(main())
