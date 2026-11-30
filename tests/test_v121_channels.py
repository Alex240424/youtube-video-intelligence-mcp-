"""FR-2 live-failure reproductions using synthetic, query-sensitive catalogs."""
from __future__ import annotations

import unittest
from unittest.mock import patch
from test_v12_regressions import NoisyCatalog
from yt_mcp.config import get_config
from yt_mcp.providers.base import CallRecord, ProviderResult
from yt_mcp.services.quota_guard import QuotaGuard
from yt_mcp.services.similar_channels import spaced_entries, subject_terms
from yt_mcp.tools.registry import ToolRegistry


class KeywordCatalog(NoisyCatalog):
    """Unlike permissive fixtures, a query only exposes its matching videos."""
    def __init__(self):
        super().__init__()
        self.windows = []

    def search_videos(self, query, *, max_results=25, language=None):
        self.search_queries.append(query)
        terms = set(subject_terms(query))
        hits = [v.id for v in self._videos.values() if terms <= set(subject_terms(v.title))]
        # Prefer nonseed channels so a long seed series doesn't hide candidates.
        hits.sort(key=lambda v: self._videos[v].channel_id.endswith('_seed'))
        return ProviderResult(hits[:max_results], [CallRecord('search.list', 100)])

    def list_playlist_items(self, playlist_id, *, max_items=50):
        self.windows.append((playlist_id,max_items))
        return super().list_playlist_items(playlist_id,max_items=max_items)


def multi_topic_case():
    p = KeywordCatalog()
    seed = p.add_channel('seed','7Indigo2Copper','Visual mathematics, calculus, linear algebra, information theory and probability.',('https://en.wikipedia.org/wiki/Knowledge',))
    # A recent run of one series; useful subject evidence is deeper in the window.
    for _ in range(28):
        p.add_video(seed,'Information theory entropy')
    for title in ['Linear algebra matrices','Linear algebra vectors','Calculus derivatives','Calculus integrals','Probability distributions','Probability random variables']*7:
        p.add_video(seed,title)
    good = []
    for key,title,desc,uploads in [
        ('linear','Matrix Lecturer','Linear algebra and mathematics',['Linear algebra matrices','Linear algebra vectors','Linear algebra eigenvectors']),
        ('calc','Derivative Lecturer','Calculus and mathematics',['Calculus derivatives','Calculus integrals','Calculus limits']),
        ('prob','Randomness Lecturer','Probability and statistics',['Probability distributions','Probability random variables','Probability expectation']),
        ('info','Entropy Lecturer','Information theory',['Information theory entropy','Information theory coding','Information theory compression']),
    ]:
        cid=p.add_channel(key,title,desc)
        good.append(cid)
        for t in uploads:p.add_video(cid,t)
    mixed=p.add_channel('mixed','Unrelated Clips','Information theory and cooking')
    p.add_video(mixed,'Information theory entropy')
    for _ in range(12):p.add_video(mixed,'Sourdough bread cooking recipe')
    brand=p.add_channel('brand','7Indigo2Copper Fan Music','Indigo Copper music')
    for _ in range(4):p.add_video(brand,'Indigo Copper music song')
    generic=p.add_channel('generic','News Bulletin','Daily information')
    for _ in range(3):p.add_video(generic,'Information about politics')
    return p,seed,good,{mixed,brand,generic}


class ChannelDiversityTests(unittest.TestCase):
    def test_spaced_entries_include_older_end_and_are_unique(self):
        sample=spaced_entries(list(range(150)),45)
        self.assertEqual((sample[0],sample[-1],len(set(sample))),(0,149,45))
        self.assertEqual(spaced_entries([1,2],45),[1,2])

    def test_recent_series_does_not_monopolize_all_queries(self):
        p,seed,good,noise=multi_topic_case()
        response=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(response.ok,response.error)
        d=response.data
        self.assertGreater(d['seed_profile']['uploads_fetched'],15)
        self.assertEqual(d['seed_profile']['videos_sampled'],45)
        self.assertGreaterEqual(len(d['discovery_queries']),3)
        self.assertLessEqual(len(d['discovery_queries']),4)
        subjects=set(' '.join(d['discovery_queries']).split())
        self.assertGreaterEqual(len(subjects & {'calculus','algebra','probability'}),2)
        self.assertFalse(subjects & {'indigo','copper','knowledge'})
        got={v['channel_id'] for v in d['results']}
        self.assertGreaterEqual(len(got & set(good)),2)
        self.assertFalse(got & noise)
        self.assertTrue(d['discovery_diagnostics']['fallback_used'])
        self.assertEqual(d['dropped'],len(d['discovery_diagnostics']['rejected_candidates']))
        self.assertEqual(d['candidates_considered'],d['qualified_candidates']+d['dropped'])
        self.assertLessEqual(d['discovery_diagnostics']['channels_independently_sampled'],get_config().channels.candidate_sampling)
        for r in d['results']:
            self.assertAlmostEqual(r['score'],sum(x['contribution'] for x in r['reasons']),delta=.00006)
            self.assertEqual(r['profile_evidence']['basis'],'sampled_uploads')
            self.assertGreaterEqual(r['profile_evidence']['overlap_fraction'],.25)
        self.assertEqual(len(p.windows),len(set(p.windows)))

    def test_fallback_finds_match_when_first_two_searches_are_empty(self):
        p,seed,good,_=multi_topic_case()
        original=p.search_videos
        def first_empty(query,**kwargs):
            if len(p.search_queries)<2:
                p.search_queries.append(query)
                return ProviderResult([], [CallRecord('search.list',100)])
            return original(query,**kwargs)
        with patch.object(p,'search_videos',side_effect=first_empty):
            r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertTrue(r.data['discovery_diagnostics']['fallback_used'])
        self.assertGreater(len(r.data['results']),0)
        self.assertTrue(set(good)&{v['channel_id'] for v in r.data['results']})
        self.assertEqual(len(p.search_queries),4)

    def test_no_fallback_when_initial_results_are_sufficient(self):
        p,seed,_,_=multi_topic_case()
        r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':1})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(len(r.data['results']),1)
        self.assertFalse(r.data['discovery_diagnostics']['fallback_used'])
        self.assertEqual(len(p.search_queries),2)

    def test_empty_results_have_diagnostics_and_bounded_searches(self):
        p,seed,_,_=multi_topic_case()
        p._videos={k:v for k,v in p._videos.items() if v.channel_id==seed}
        r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data['results'],[])
        self.assertEqual(r.data['qualified_candidates'],0)
        self.assertEqual(len(p.search_queries),4)
        self.assertTrue(r.data['discovery_diagnostics']['fallback_used'])
        self.assertTrue(all(x['candidate_channels']==0 for x in r.data['discovery_diagnostics']['searches']))

    def test_candidate_search_hit_is_not_a_channel_profile(self):
        p,seed,good,_=multi_topic_case()
        original=p.list_playlist_items
        def no_uploads(playlist_id,**kwargs):
            if playlist_id!='UU'+seed[2:]:
                return ProviderResult([], [CallRecord('playlistItems.list',1)])
            return original(playlist_id,**kwargs)
        with patch.object(p,'list_playlist_items',side_effect=no_uploads):
            r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data['results'],[])
        self.assertGreater(r.data['discovery_diagnostics']['rejection_counts'].get('no_available_uploads',0),0)

    def test_insufficient_budget_fails_before_any_provider_call(self):
        p,seed,_,_=multi_topic_case()
        guard=QuotaGuard(daily_budget=399)
        with patch.object(p,'get_channels',wraps=p.get_channels) as channels:
            r=ToolRegistry(p,quota_guard=guard).dispatch('find_similar_channels',{'channel':seed})
        self.assertFalse(r.ok)
        self.assertEqual(r.error.code.value,'BUDGET_INSUFFICIENT')
        channels.assert_not_called()
        self.assertEqual(r.quota.spent,0)
        self.assertEqual(guard.remaining,399)

    def test_name_used_as_real_subject_in_uploads_is_not_discarded(self):
        p=KeywordCatalog()
        seed=p.add_channel('seed','Synthetic Tutor','Calculus derivatives and integrals')
        for title in ['Calculus derivatives','Calculus integrals','Calculus limits']:
            p.add_video(seed,title)
        good=p.add_channel('good','Calculus')
        for title in ['Calculus derivatives','Calculus integrals','Calculus continuity']:
            p.add_video(good,title)
        bad=p.add_channel('bad','Calculus Reposts','Calculus derivatives and integrals')
        for title in ['Cooking pasta','Cooking rice','Cooking bread']:
            p.add_video(bad,title,tags=('calculus derivatives','calculus integrals'))
        r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertIn(good,{x['channel_id'] for x in r.data['results']})
        self.assertNotIn(bad,{x['channel_id'] for x in r.data['results']})

    def test_independent_sampling_cap_is_enforced(self):
        p=NoisyCatalog()
        seed=p.add_channel('seed','Tutor','Linear algebra and matrices')
        p.add_video(seed,'Linear algebra matrices')
        p.add_video(seed,'Linear algebra vectors')
        for i in range(24):
            c=p.add_channel('c'+str(i),'Lecturer '+str(i),'Linear algebra')
            p.add_video(c,'Linear algebra matrices')
            p.add_video(c,'Linear algebra vectors')
        # Return the maximum permitted number of unique candidate channels
        # despite the noisy fixture's normal 25-video cap.
        def search(q,**kwargs):
            p.search_queries.append(q)
            vids=list(dict((v.channel_id,v.id) for v in p._videos.values()).values())
            return ProviderResult(vids[:25],[CallRecord('search.list',100)])
        with patch.object(p,'search_videos',side_effect=search):
            r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':25})
        self.assertTrue(r.ok,r.error)
        d=r.data['discovery_diagnostics']
        self.assertEqual(d['channels_independently_sampled'],20)
        self.assertEqual(d['rejection_counts'].get('independent_sample_budget'),4)
        self.assertEqual(r.data['candidates_considered'],24)
        self.assertEqual(r.data['qualified_candidates'],20)

    def test_live_http_paging_and_persistent_budget_with_mock_transport(self):
        import tempfile
        from pathlib import Path
        import httpx
        from yt_mcp.providers.live import BASE_URL, YouTubeProvider
        from yt_mcp.services.persistent_quota import PersistentQuotaGuard
        p,seed,good,noise=multi_topic_case()
        # Realistic ID for the live provider's strict input validator.
        remap={cid:'UC'+f'{i:022d}' for i,cid in enumerate(p._channels)}
        reverse={v:k for k,v in remap.items()}
        ledger=[]
        def handler(request):
            endpoint=request.url.path.rsplit('/',1)[-1]
            params=request.url.params
            self.assertEqual(request.method,'GET')
            ledger.append(endpoint)
            if endpoint=='channels':
                ids=params['id'].split(',')
                items=[]
                for cid in ids:
                    c=p._channels[reverse[cid]]
                    items.append({'id':cid,'snippet':{'title':str(c.title),'description':str(c.description)},'statistics':{'subscriberCount':'10000'},'contentDetails':{'relatedPlaylists':{'uploads':'UU'+cid[2:]}},'topicDetails':{'topicCategories':list(c.topic_keywords)}})
                return httpx.Response(200,json={'items':items})
            if endpoint=='playlistItems':
                cid=reverse['UC'+params['playlistId'][2:]]
                all_vids=[v for v in p._videos.values() if v.channel_id==cid]
                start=int(params.get('pageToken','0')); end=start+int(params['maxResults'])
                body={'items':[{'contentDetails':{'videoId':v.id},'snippet':{'title':str(v.title),'position':i}} for i,v in enumerate(all_vids[start:end],start)]}
                if end<len(all_vids):body['nextPageToken']=str(end)
                return httpx.Response(200,json=body)
            if endpoint=='videos':
                return httpx.Response(200,json={'items':[{'id':v.id,'snippet':{'title':str(v.title),'description':str(v.description),'tags':list(v.tags),'channelId':remap[v.channel_id],'channelTitle':str(v.channel_title),'defaultAudioLanguage':'en'},'contentDetails':{'duration':'PT10M'}} for v in [p._videos[x] for x in params['id'].split(',')]]})
            if endpoint=='search':
                hits=p.search_videos(params['q'],max_results=int(params['maxResults'])).value
                return httpx.Response(200,json={'items':[{'id':{'videoId':x}} for x in hits]})
            self.fail('Unexpected HTTP endpoint '+endpoint)
        with tempfile.TemporaryDirectory() as tmp, httpx.Client(base_url=BASE_URL,transport=httpx.MockTransport(handler)) as client:
            path=Path(tmp)/'quota.sqlite3'
            guard=PersistentQuotaGuard(path)
            backend=YouTubeProvider(api_key='fixture-key',oauth_token='fixture-access',client=client)
            r=ToolRegistry(backend,guard).dispatch('find_similar_channels',{'channel':remap[seed],'max_results':5})
            self.assertTrue(r.ok,r.error)
            self.assertGreaterEqual(len(r.data['results']),2)
            self.assertTrue(set(remap[x] for x in good)&{x['channel_id'] for x in r.data['results']})
            self.assertGreaterEqual(ledger.count('playlistItems'),2)
            self.assertEqual(ledger.count('search'),4)
            spent=sum(100 if endpoint=='search' else 1 for endpoint in ledger)
            self.assertEqual(r.quota.spent,spent)
            self.assertEqual(PersistentQuotaGuard(path).spent_today,spent)
            self.assertEqual(PersistentQuotaGuard(path).remaining,10000-spent)
