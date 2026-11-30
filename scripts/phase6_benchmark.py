"""TR-5: reproducible paired cold/warm MCP handler benchmarks; recorded by default.

Live mode is explicit, read-only on YouTube, and writes aggregate metrics only.
A playlist proposal is local state, not a YouTube write. No create tool is allowed.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
FIX = ROOT / 'tests' / 'fixtures' / 'rich'
TARGETS = ROOT / 'evaluation' / 'performance_targets.json'


def percentile95(values):
    return sorted(values)[math.ceil(.95 * len(values)) - 1]


def summarize(rows, targets):
    result = []
    for tool in dict.fromkeys(r['tool'] for r in rows):
        for state in ('cold', 'warm'):
            group = [r for r in rows if r['tool'] == tool and r['cache_state'] == state]
            if not group:
                continue
            ok = [r for r in group if r['ok']]
            times = [r['latency_ms'] for r in ok]
            p95 = percentile95(times) if times else None
            target = targets[tool]
            result.append(dict(tool=tool, cache_state=state, attempted=len(group), successful=len(ok),
                median_ms=statistics.median(times) if times else None, p95_ms=p95,
                mean_credits=statistics.mean(r['credits'] for r in group),
                mean_cache_hits=statistics.mean(r['cache_hits'] for r in group), target_ms=target,
                meets_provisional_target=(len(ok)==len(group) and p95 <= target) if times else False))
    return result


def worklist(live, playlist_id=None):
    return {
        'get_video_details': {'video': 'aircAruvnKk' if live else 'synth_vid01'},
        'find_similar_videos': {'video': 'aircAruvnKk' if live else 'synth_vid01', 'max_results': 5},
        'find_similar_channels': {'channel': 'UCYO_jab_esuFRV4b17AJtAw' if live else 'UC_synth_educational', 'max_results': 5},
        'recommend_videos': {'max_results': 5},
        'analyze_engagement': {'scope': 'all', 'bucket': 'month'},
        'plan_playlist': {'topic': 'Neural networks for beginners' if live else 'quantum',
                          'total_duration_seconds': 1800, 'min_video_seconds': 120, 'max_video_seconds': 1200, 'language': 'en'},
        **({'analyze_playlist': {'playlist_id': playlist_id if live else 'PL_synth_quantum_studies'}} if not live or playlist_id else {}),
    }


def reserve_bound(tool, cfg):
    # Matches canonical registry's read-only conservative reservation formulas.
    l, q = cfg.quota.costs.list, cfg.quota.costs.search
    library = 30 + (cfg.library.max_likes+49)//50 + cfg.library.max_playlists*(10+(cfg.library.max_playlist_items+49)//50)
    base = {'get_video_details': l, 'find_similar_videos': cfg.similarity.max_searches*q+(11+(cfg.similarity.max_candidates+49)//50)*l,
            'find_similar_channels': cfg.channels.max_searches*q+(12+3*cfg.channels.max_searches+11*cfg.channels.candidate_sampling)*l,
            'recommend_videos': q+(library+32)*l, 'analyze_engagement': library*l,
            'plan_playlist': 2*q+(cfg.planner.max_candidates+49)//50*l, 'analyze_playlist': 12*l}
    return base[tool]*cfg.retry.max_attempts


def invoke(server, tool, args, seq):
    start = time.perf_counter_ns()
    response = server.handle_jsonrpc({'jsonrpc':'2.0','id':seq,'method':'tools/call','params':{'name':tool,'arguments':args}})
    # Include parsing the MCP content envelope in measured latency.
    r = json.loads(response['result']['content'][0]['text'])
    elapsed = (time.perf_counter_ns()-start)/1e6
    data=r.get('data') or {}
    # Never export returned titles, IDs, library contents, tokens or proposal hashes.
    count=len(data['results']) if isinstance(data.get('results'),list) else None
    feasible=all(v.get('met',False) for v in data['constraint_report'].values()) if 'constraint_report' in data else None
    return dict(latency_ms=elapsed, ok=r['ok'], error_code=(r['error'] or {}).get('code'),
                credits=r['quota']['spent'], cache_hits=r['quota']['cache_hits'], result_count=count,
                candidates_considered=data.get('candidates_considered'), proposal_feasible=feasible)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', action='store_true')
    p.add_argument('--trials', type=int, help='Paired trials per tool; default 30 recorded, 1 live')
    p.add_argument('--tool', choices=list(worklist(False)), action='append')
    p.add_argument('--playlist-id', help='Optional existing playlist ID for live analysis; never saved in report')
    p.add_argument('--max-live-credits', type=int, default=4000, help='Run cap including worst-case next reservation')
    p.add_argument('--output', type=Path, required=True, help='New JSON path, CSV written alongside')
    a = p.parse_args()
    trials = a.trials if a.trials is not None else (1 if a.live else 30)
    if not 1 <= trials <= (2 if a.live else 100):
        p.error('Trials must be 1..2 live or 1..100 recorded')
    if not 1 <= a.max_live_credits <= 5000:
        p.error('Live cap must be 1..5000')
    if a.output.suffix.lower() != '.json' or a.output.exists() or a.output.with_suffix('.csv').exists():
        p.error('Choose a new .json path (and matching .csv)')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    os.environ.update(YT_PROVIDER='live' if a.live else 'recorded', YT_CONFIG_PATH=str(ROOT/'config.toml'))
    os.environ.pop('YT_FIXTURES_DIR', None)
    from yt_mcp.server import MCPServer
    from yt_mcp.providers.recorded import RecordedProvider
    from yt_mcp.config import get_config
    from yt_mcp import __version__
    cfg = get_config()
    if cfg.server.provider != ('live' if a.live else 'recorded'):
        raise SystemExit('Provider mode mismatch; no requests made.')
    workloads = worklist(a.live, a.playlist_id)
    if a.tool:
        if any(t not in workloads for t in a.tool):
            p.error('Live analyze_playlist requires --playlist-id')
        workloads = {t: workloads[t] for t in dict.fromkeys(a.tool)}
    limits = json.loads(TARGETS.read_text(encoding='utf-8'))
    targets = limits['live_p95_ms' if a.live else 'recorded_p95_ms']
    rows, skipped = [], []
    spent = 0
    stop = False
    for tool, args in workloads.items():
        for trial in range(1, trials+1):
            if stop:
                skipped.append({'tool':tool,'trial':trial,'reason':'Stopped after live error'}); continue
            server = MCPServer() if a.live else MCPServer(provider=RecordedProvider(FIX))
            server.registry.approval = lambda _: False
            server.handle_jsonrpc({'jsonrpc':'2.0','id':0,'method':'initialize','params':{}})
            for state in ('cold','warm'):
                if a.live and (spent+reserve_bound(tool,cfg)>a.max_live_credits or reserve_bound(tool,cfg)>server.registry.quota_guard.remaining):
                    skipped.append({'tool':tool,'trial':trial,'cache_state':state,'reason':'Conservative reservation exceeds run or daily budget'})
                    break
                row = invoke(server,tool,args,len(rows)+1)
                row.update(tool=tool,trial=trial,cache_state=state)
                rows.append(row); spent += row['credits']
                if a.live and not row['ok']:
                    stop = True; break
            backend = getattr(server.registry.provider,'provider',None)
            if a.live and backend is not None:
                backend._client.close()
        print(f'{tool}: {sum(r["ok"] for r in rows if r["tool"]==tool)} successful calls',flush=True)
    summary = summarize(rows,targets)
    report = dict(server_version=__version__, mode='live' if a.live else 'recorded_rich_fixture',
        measured_at_utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(), os=platform.system(),
        cpu=platform.machine(), logical_cpus=os.cpu_count(), config_sha256=hashlib.sha256((ROOT/'config.toml').read_bytes()).hexdigest(),
        fixture_sha256={} if a.live else {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in FIX.glob('*.json')},
        trials_per_tool=trials, timing_scope='MCP handle_jsonrpc + response parsing; excludes process startup, stdio and Claude',
        targets_status=limits['status'], live_run_cap=a.max_live_credits if a.live else None,
        total_credits=spent, skipped=skipped, rows=rows, summary=summary)
    with a.output.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2); f.write('\n')
    with a.output.with_suffix('.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['tool','trial','cache_state','latency_ms','ok','error_code','credits','cache_hits','result_count','candidates_considered','proposal_feasible']); w.writeheader(); w.writerows(rows)
    for s in summary:
        print(f"{s['tool']:24} {s['cache_state']:4} n={s['successful']}/{s['attempted']} median={s['median_ms'] or 0:.2f} ms p95={s['p95_ms'] or 0:.2f} ms credits={s['mean_credits']:.1f} hits={s['mean_cache_hits']:.1f}")
    print(f'Credits: {spent} ({"live local" if a.live else "simulated across independent runs"}); skipped: {len(skipped)}; reports: {a.output.name}, {a.output.with_suffix(".csv").name}')
    return 1 if skipped or not rows or any(not s['meets_provisional_target'] for s in summary) else 0


if __name__=='__main__':
    sys.exit(main())
