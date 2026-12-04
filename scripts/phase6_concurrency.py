"""TR-6 partial: two isolated mock-auth sessions and a shared durable quota ledger.
No real OAuth credentials, user accounts, live network, or production DB access.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
os.environ['YT_PROVIDER'] = 'recorded'
os.environ['YT_CONFIG_PATH'] = str(ROOT/'config.toml')
sys.path.insert(0,str(ROOT/'src'))
import httpx
from yt_mcp.auth.scope_manager import WRITE_SCOPE
from yt_mcp.providers.cache import MemoryCache
from yt_mcp.providers.live import YouTubeProvider, BASE_URL
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.persistent_quota import PersistentQuotaGuard
from yt_mcp.services.persistent_proposals import PersistentProposalStore
from yt_mcp.tools.registry import ToolRegistry


def evaluate(rounds=10):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = root/'ledger'/'quota.sqlite3'
        names = ('synthetic_a','synthetic_b')
        guards = {n:PersistentQuotaGuard(path) for n in names}
        barrier = threading.Barrier(2, timeout=10)
        def worker(ns):
            counts = {'subscriptions':0,'videos':0}
            def handler(req):
                assert req.method=='GET'
                endpoint=req.url.path.rsplit('/',1)[-1]
                counts[endpoint]+=1
                if endpoint=='subscriptions':
                    assert req.headers['Authorization']==f'Bearer mock-{ns}'
                    if counts[endpoint]==1: barrier.wait()
                    return httpx.Response(200,json={'items':[{'snippet':{'title':ns,'resourceId':{'channelId':'UC_'+ns},'publishedAt':'2024-01-01T00:00:00Z'}}]})
                assert endpoint=='videos'
                return httpx.Response(200,json={'items':[{'id':'abcdefghijk','snippet':{'title':ns,'channelId':'UC_'+ns,'channelTitle':ns},'contentDetails':{'duration':'PT5M'},'status':{'privacyStatus':'public'}}]})
            # Same mock video ID, deliberately different session values as a cache isolation probe.
            with httpx.Client(base_url=BASE_URL,transport=httpx.MockTransport(handler)) as client:
                provider=YouTubeProvider(api_key='mock-key',oauth_token=f'mock-{ns}',client=client)
                provider.scopes=[WRITE_SCOPE]
                cache=MemoryCache(provider)
                reg=ToolRegistry(cache,quota_guard=guards[ns])
                credits=hits=0
                for i in range(rounds):
                    engagement=reg.dispatch('analyze_engagement',{'scope':'subscriptions'},user_ns=ns)
                    assert engagement.ok,engagement.error
                    assert engagement.data['total_items']==1
                    assert engagement.data['top_channels'][0]['name']==ns
                    vid=reg.dispatch('get_video_details',{'video':'abcdefghijk'},user_ns=ns)
                    assert vid.ok and vid.data['title']==ns
                    assert vid.quota.cache_hits==int(i>0)
                    credits+=engagement.quota.spent+vid.quota.spent
                    hits+=vid.quota.cache_hits
                assert counts=={'subscriptions':rounds,'videos':1},counts
                assert credits==rounds+1
                return {'namespace':ns,'requests':2*rounds,'http_attempts':sum(counts.values()),'credits':credits,'cache_hits':hits,'cache_entries':len(cache.store)}
        with ThreadPoolExecutor(max_workers=2) as pool:
            sessions=list(pool.map(worker,names))
        for ns in names:
            status=guards[ns].status(ns)
            assert status['spent_today']==2*(rounds+1)
            assert status['reserved_units']==0
            assert status['recent_calls'] and all(r['user_ns']==ns for r in status['recent_calls'])
            if rounds<20:
                assert sum(r['units'] for r in status['recent_calls'])==rounds+1
        # Check namespace lookup against shared proposal storage. No writes to YouTube.
        store=PersistentProposalStore(root/'proposals'/'plans.sqlite3')
        def proposal(ns):
            reg=ToolRegistry(RecordedProvider(ROOT/'tests'/'fixtures'),proposal_store=store)
            result=reg.dispatch('plan_playlist',{'topic':'quantum','total_duration_seconds':1800,'max_video_seconds':1200},user_ns=ns)
            assert result.ok,result.error
            return result.data
        with ThreadPoolExecutor(max_workers=2) as pool:
            plans=list(pool.map(proposal,names))
        assert plans[0]['content_hash'] != plans[1]['content_hash']
        for i in range(2):
            assert store.get(plans[i]['proposal_id'],names[i]) is not None
            assert store.get(plans[i]['proposal_id'],names[1-i]) is None
        # Shared cap race: exactly one of two simultaneous 8-credit reservations fits a 10-credit budget.
        racepath=root/'race'/'quota.sqlite3'
        raceguards=[PersistentQuotaGuard(racepath,daily_budget=10) for _ in names]
        start=threading.Barrier(2,timeout=10); held=threading.Barrier(2,timeout=10)
        def race(i):
            g=raceguards[i]; start.wait(); r=None
            try: r=g.reserve(names[i],8)
            except RuntimeError as e: assert 'BUDGET_INSUFFICIENT' in str(e)
            held.wait()
            if r:
                g.charge_attempt(r,8,'synthetic_race',action='list'); g.commit(r,8,'synthetic_race')
            return r is not None
        with ThreadPoolExecutor(max_workers=2) as pool: admitted=list(pool.map(race,range(2)))
        assert sum(admitted)==1
        assert raceguards[0].remaining==2 and raceguards[0].status()['reserved_units']==0
        return {'mode':'mock HTTP / separate session registries / shared temporary SQLite ledger',
                'sessions':sessions,'global_credits':2*(rounds+1),'reserved_after':0,
                'parallel_overlap_verified':'barrier in both first authenticated HTTP requests',
                'cross_namespace_proposal_access_denied':True,'reservation_race':{'admitted':sum(admitted),'rejected':1,'spent':8,'remaining':2},
                'limitation':'Live stdio deployment uses one anon OAuth session per local configuration. No simultaneous independent Google accounts demonstrated. Shared project quota aggregate/by-tool totals are intentionally visible; recent charge rows are namespace filtered. Cache separation here depends on distinct registry/provider/cache instances, not a multi-tenant shared cache.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.output and args.output.exists(): parser.error('Choose a new output path')
    result=evaluate()
    text=json.dumps(result,indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('x',encoding='utf-8') as f: f.write(text+'\n')
    print(text)
    print('PASS scoped mock concurrency; full multi-authorized-user deployment remains unverified.')
