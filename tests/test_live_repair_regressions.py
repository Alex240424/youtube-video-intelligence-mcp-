"""Canonical tests for defects found during Windows / Claude live testing.

HTTP calls use MockTransport; no real account, credentials or Google API calls.
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import httpx
from yt_mcp.auth.scope_manager import READ_SCOPE, WRITE_SCOPE
from yt_mcp.auth.token_store import TokenRecord, TokenStore
from yt_mcp.auth.refresh import refresh_access_token
from yt_mcp.approval import local_approval, terminal_approval, desktop_approval
from yt_mcp.core.similarity import score_video_similarity, score_channel_similarity
from yt_mcp.core.planner import select_playlist
from yt_mcp.core.engagement import compute_engagement_summary, compare_engagement_periods
from yt_mcp.models.user_item import UserItem
from yt_mcp.providers.live import YouTubeProvider, BASE_URL
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.providers.cache import MemoryCache
from yt_mcp.services.persistent_quota import PersistentQuotaGuard
from yt_mcp.services.persistent_proposals import PersistentProposalStore
from yt_mcp.tools.registry import ToolRegistry
from yt_mcp.config import get_config, config

NOW = datetime(2026, 11, 26, 12, tzinfo=timezone.utc)
FIXTURES = Path(__file__).resolve().parent / 'fixtures'


def mock_provider(handler):
    client = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    p = YouTubeProvider(api_key='mock-key', oauth_token='mock-token', client=client)
    p.scopes = [WRITE_SCOPE]
    return p


def plan(registry):
    r = registry.dispatch('plan_playlist', {'topic':'quantum','total_duration_seconds':1800,'max_video_seconds':1200})
    assert r.ok, r.error
    return {'proposal_id':r.data['proposal_id'],'confirmation_token':r.data['content_hash']}


class RankingTests(unittest.TestCase):
    def test_zero_text_overlap_keeps_text_weight(self):
        kwargs = dict(seed_id='s',seed_channel_id='a',seed_category_id='27',seed_duration=1120,seed_language='en',
                      cand_id='c',cand_channel_id='a',cand_category_id='27',cand_duration=56,cand_language='en',
                      s_text=0,shared_terms=[],weights=get_config().similarity.weights.model_dump())
        score, reasons = score_video_similarity(**kwargs)
        # v1.2 intentionally reduces non-text weights; zero overlap must
        # still retain the text denominator rather than renormalize away.
        expected = sum(kwargs['weights'][k] for k in ('category','channel','language'))
        self.assertAlmostEqual(score, expected, places=4)
        self.assertAlmostEqual(score, sum(r['contribution'] for r in reasons), places=4)
        kwargs.update(cand_channel_id='b',cand_duration=1120,s_text=.8,shared_terms=['neural','network'])
        relevant, _ = score_video_similarity(**kwargs)
        self.assertGreater(relevant,score)

    def test_small_positive_duration_contribution_explained(self):
        score, reasons = score_video_similarity('s','a','27',1120,'en','c','a','27',2245,'en',0,[],get_config().similarity.weights.model_dump())
        self.assertTrue(any(r['signal']=='duration' for r in reasons))
        self.assertAlmostEqual(score,sum(r['contribution'] for r in reasons),delta=.00006)

    def test_unknown_languages_are_not_a_positive_match(self):
        score, reasons = score_video_similarity('s','a',None,100,None,'c','b',None,100,None,0,[],get_config().similarity.weights.model_dump())
        self.assertFalse(any(r['signal']=='language' for r in reasons))
        self.assertAlmostEqual(score,sum(r['contribution'] for r in reasons),delta=.00006)

    def test_channel_low_positive_contributions_explained(self):
        score,reasons=score_channel_similarity(.25,['math'],['math'],100,300,None,None,None,None,1000,20000,get_config().channels.weights.model_dump())
        self.assertAlmostEqual(score,sum(r['contribution'] for r in reasons),delta=.00006)

    def test_recommendation_explanations_sum_to_scores(self):
        p=RecordedProvider(FIXTURES/'rich')
        r=ToolRegistry(p).dispatch('recommend_videos',{'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertTrue(r.data['results'])
        self.assertGreaterEqual(r.data['coverage']['distinct_preference_items'],10)
        self.assertFalse(r.data['watch_history_used'])
        for v in r.data['results']:
            self.assertAlmostEqual(v['score'],sum(x['contribution'] for x in v['reasons']),delta=.00006)

    def test_fixture_raw_id_and_url_work_but_live_is_strict(self):
        registry=ToolRegistry(MemoryCache(RecordedProvider(FIXTURES)))
        for ref in ('UC_synth_educational','https://www.youtube.com/channel/UC_synth_educational'):
            r=registry.dispatch('find_similar_channels',{'channel':ref})
            self.assertTrue(r.ok,r.error)
            self.assertTrue(r.data['results'])
        p=mock_provider(lambda _: self.fail('Invalid ID must be rejected before HTTP'))
        r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':'UC_synth_educational'})
        self.assertEqual(r.error.code.value,'INVALID_INPUT')

    def test_unrelated_fixture_video_not_returned(self):
        r=ToolRegistry(RecordedProvider(FIXTURES)).dispatch('find_similar_videos',{'video':'synth_vid01'})
        self.assertTrue(r.ok,r.error)
        self.assertNotIn('synth_vid05',[v['video_id'] for v in r.data['results']])


class AnalyticsTests(unittest.TestCase):
    def test_category_and_full_channel_deltas(self):
        p=RecordedProvider(FIXTURES)
        v1=p.get_videos(['synth_vid01']).value[0]
        v2=p.get_videos(['synth_vid04']).value[0]
        v3=p.get_videos(['synth_vid05']).value[0]
        items_a=[UserItem(kind='liked',video=v1,added_at=NOW),UserItem(kind='liked',video=v2,added_at=NOW)]
        items_b=[UserItem(kind='liked',video=v2,added_at=NOW),UserItem(kind='liked',video=v3,added_at=NOW)]
        a=compute_engagement_summary(items_a,'all','month',NOW,top_n=1)
        b=compute_engagement_summary(items_b,'all','month',NOW,top_n=1)
        c=compare_engagement_periods(a,b)
        self.assertEqual(c['channel_share_deltas']['Quantum Lab'],0)
        self.assertEqual(c['category_share_deltas'],{'26':50.0,'28':-50.0})
        self.assertEqual(len(a['top_channels']),1)
        self.assertEqual(len(a['channel_distribution']),2)

    def test_subscription_and_missing_timestamp_are_explicit(self):
        p=RecordedProvider(FIXTURES)
        v=p.get_videos(['synth_vid01']).value[0]
        ch=p.get_channels(handle='@syntheticedu').value[0]
        rows=[UserItem(kind='liked',video=v,added_at=None),UserItem(kind='subscription',channel=ch,added_at=NOW),UserItem(kind='liked',video=None,video_id='synth_miss1',added_at=NOW)]
        result=compute_engagement_summary(rows,'all','month',NOW)
        self.assertEqual(result['entry_counts']['video_entries'],2)
        self.assertEqual(result['entry_counts']['subscription_entries'],1)
        self.assertEqual(result['entry_counts']['known_video_durations'],1)
        self.assertEqual(result['unavailable']['missing_timestamp'],1)
        self.assertEqual(result['unavailable']['unavailable_videos'],1)
        self.assertEqual(sum(r['count'] for r in result['trend']),2)
        self.assertNotIn('Most viewed',' '.join(result['highlights']))

    def test_one_tool_call_returns_both_periods(self):
        r=ToolRegistry(RecordedProvider(FIXTURES)).dispatch('analyze_engagement',{'scope':'all','period_a':{'start':'2024-01-01','end':'2024-02-01'},'period_b':{'start':'2024-02-01','end':'2024-03-01'}})
        self.assertTrue(r.ok,r.error)
        self.assertIn('category_share_deltas',r.data['comparison'])
        self.assertIn('summary',r.data['period_b'])
        self.assertIn('coverage',r.data)


class PlannerTests(unittest.TestCase):
    @staticmethod
    def video(vid, dur, score=.5, lang='en'):
        return {'id':vid,'title':vid,'channel_id':vid,'duration_seconds':dur,'language':lang,'score':score}

    def test_short_and_low_relevance_clips_excluded(self):
        rows=[self.video('short',6,.99), self.video('unrelated',300,.01),self.video('first',500),self.video('second',500)]
        chosen,report=select_playlist(rows,1000,600,min_video_seconds=60,min_relevance=.05)
        self.assertEqual({r['id'] for r in chosen},{'first','second'})
        self.assertEqual(report['min_video_seconds']['excluded_too_short'],1)
        self.assertEqual(report['topic']['excluded_low_relevance'],1)

    def test_exact_seconds_feasible(self):
        rows=[self.video('first',61),self.video('second',61),self.video('third',61)]
        chosen,report=select_playlist(rows,183,100,tolerance=0)
        self.assertEqual(sum(x['duration_seconds'] for x in chosen),183)
        self.assertTrue(report['total_seconds']['met'])

    def test_unknown_language_flag_and_primary_language(self):
        rows=[self.video('known',500,lang='en-US'),self.video('unknown',500,lang=None)]
        chosen,report=select_playlist(rows,1000,600,language='en',unknown_language_policy='include_flagged')
        self.assertEqual(len(chosen),2)
        self.assertFalse(report['language']['all_selected_have_matching_metadata'])
        self.assertEqual(report['language']['uncertain_selected'],1)
        chosen,report=select_playlist(rows,500,600,language='en',unknown_language_policy='exclude')
        self.assertEqual(len(chosen),1)
        self.assertEqual(report['language']['unknown_language_excluded'],1)

    def test_minimum_cannot_exceed_maximum(self):
        r=ToolRegistry(RecordedProvider(FIXTURES)).dispatch('plan_playlist',{'topic':'quantum','total_duration_seconds':1800,'max_video_seconds':30})
        self.assertEqual(r.error.code.value,'INVALID_INPUT')


class LiveHttpTests(unittest.TestCase):
    def test_playlist_write_query_parameters_and_auth(self):
        seen=[]
        def handler(req):
            seen.append(req)
            self.assertEqual(req.headers['Authorization'],'Bearer mock-token')
            self.assertNotIn('key',req.url.params)
            if req.url.path.endswith('/playlists'):
                self.assertEqual(req.url.params['part'],'snippet,status')
                self.assertEqual(json.loads(req.content)['status']['privacyStatus'],'private')
                return httpx.Response(200,json={'id':'PL_fixture'})
            self.assertEqual(req.url.params['part'],'snippet')
            self.assertEqual(json.loads(req.content)['snippet']['resourceId']['videoId'],'synth_vid01')
            return httpx.Response(200,json={'id':'item'})
        p=mock_provider(handler)
        self.assertEqual(p.create_playlist('Test','Synthetic').value.id,'PL_fixture')
        p.add_playlist_item('PL_fixture','synth_vid01')
        self.assertEqual(len(seen),2)

    def test_http_400_nonretryable_and_does_not_expose_body(self):
        calls=[]
        def handler(req):
            calls.append(req)
            return httpx.Response(400,json={'error':{'message':'private information','errors':[{'reason':'required'}]}})
        r=ToolRegistry(mock_provider(handler)).dispatch('get_video_details',{'video':'aircAruvnKk'})
        self.assertEqual(r.error.code.value,'INVALID_INPUT')
        self.assertFalse(r.error.retryable)
        self.assertNotIn('private information',r.error.message)
        self.assertEqual(len(calls),1)

    def test_no_automatic_post_retry(self):
        seen=[]
        def handler(req):
            seen.append(req)
            return httpx.Response(503,json={'error':{}})
        with self.assertRaisesRegex(RuntimeError,'API_UNAVAILABLE'):
            mock_provider(handler).create_playlist('Test','Test')
        self.assertEqual(len(seen),1)

    def test_missing_dates_and_language_conflicts(self):
        def handler(req):
            return httpx.Response(200,json={'items':[{'id':'synth_vid01','snippet':{'title':'Machine Learning (Hindi)','defaultLanguage':'en','channelId':'UC_synth_educational','channelTitle':'Synthetic'},'contentDetails':{'duration':'PT12M'}}]})
        v=mock_provider(handler).get_videos(['synth_vid01']).value[0]
        self.assertIsNone(v.published_at)
        self.assertIsNone(v.language)
        self.assertEqual(v.language_basis,'conflicting_metadata')

    def test_audio_language_preferred_over_description_language(self):
        def handler(req):
            return httpx.Response(200,json={'items':[{'id':'synth_vid01','snippet':{'title':'Machine Learning','defaultLanguage':'en','defaultAudioLanguage':'hi-IN','channelId':'UC_synth_educational','channelTitle':'Synthetic'},'contentDetails':{'duration':'PT12M'}}]})
        v=mock_provider(handler).get_videos(['synth_vid01']).value[0]
        self.assertEqual(v.language,'hi')
        self.assertEqual(v.language_basis,'audio_language_metadata')

    def test_subscription_paging_and_limit_coverage(self):
        seen=[]
        def handler(req):
            token=req.url.params.get('pageToken')
            seen.append(token)
            n=1 if token is None else 2
            body={'items':[{'snippet':{'resourceId':{'channelId':f'UC_fixture{n}'},'title':'Synthetic'}}]}
            if token is None: body['nextPageToken']='second'
            return httpx.Response(200,json=body)
        p=mock_provider(handler)
        res=p.list_subscriptions(max_items=2)
        self.assertEqual(seen,[None,'second'])
        self.assertEqual(len(res.value),2)
        self.assertFalse(res.truncated)
        self.assertIsNone(res.value[0].added_at)
        res=p.list_subscriptions(max_items=1)
        self.assertTrue(res.truncated)

    def test_likes_paging_and_metadata_batching(self):
        def handler(req):
            if req.url.path.endswith('/videos'):
                ids=req.url.params['id'].split(',')
                return httpx.Response(200,json={'items':[{'id':vid,'snippet':{'title':'Synthetic','channelId':'UC_fixture','channelTitle':'Synthetic'},'contentDetails':{'duration':'PT2M'}} for vid in ids]})
            second=req.url.params.get('pageToken')
            body={'items':[{'contentDetails':{'videoId':'synth_vid02' if second else 'synth_vid01'},'snippet':{}}]}
            if not second: body['nextPageToken']='second'
            return httpx.Response(200,json=body)
        res=mock_provider(handler).list_liked(max_items=100)
        self.assertEqual(len(res.value),2)
        self.assertEqual(len(res.calls),3)
        self.assertEqual(res.page_count,2)
        self.assertTrue(all(i.video.duration_seconds==120 for i in res.value))

    def test_own_playlist_paging(self):
        def handler(req):
            token=req.url.params.get('pageToken')
            body={'items':[{'id':'PL_second' if token else 'PL_first','snippet':{'title':'Synthetic'}}]}
            if token is None: body['nextPageToken']='second'
            return httpx.Response(200,json=body)
        res=mock_provider(handler).list_own_playlists()
        self.assertEqual(len(res.value),2)
        self.assertEqual(len(res.calls),2)

    def test_channel_batches_over_fifty(self):
        batches=[]
        def handler(req):
            ids=req.url.params['id'].split(','); batches.append(len(ids))
            return httpx.Response(200,json={'items':[{'id':i,'snippet':{'title':'Synthetic'}} for i in ids]})
        res=mock_provider(handler).get_channels(ids=[f'UC_fixture{i}' for i in range(51)])
        self.assertEqual(batches,[50,1])
        self.assertEqual(len(res.value),51)


class PersistentStateTests(unittest.TestCase):
    def test_persistent_quota_coordinates_processes_and_resets(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'quota.sqlite3'; clock=[NOW]
            a=PersistentQuotaGuard(path,100,clock=lambda:clock[0]); b=PersistentQuotaGuard(path,100,clock=lambda:clock[0])
            r=a.reserve('anon',70)
            a.charge_attempt(r,20,'test')
            self.assertEqual(b.remaining,30)
            with self.assertRaisesRegex(RuntimeError,'BUDGET_INSUFFICIENT'):
                b.reserve('anon',31)
            a.commit(r,20,'test')
            self.assertEqual(b.remaining,80)
            self.assertEqual(b.spent_today,20)
            self.assertEqual(b.status()['by_tool'],{'test':20})
            clock[0]+=timedelta(days=1)
            self.assertEqual(b.remaining,100)

    def test_durable_charge_before_mock_http_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'quota.sqlite3'; q=PersistentQuotaGuard(path,100)
            def handler(req):
                self.assertEqual(PersistentQuotaGuard(path,100).spent_today,1)
                return httpx.Response(400,json={'error':{}})
            r=ToolRegistry(mock_provider(handler),quota_guard=q).dispatch('get_video_details',{'video':'aircAruvnKk'})
            self.assertFalse(r.ok)
            self.assertEqual(r.quota.spent,1)
            self.assertEqual(r.quota.remaining,99)
            self.assertEqual(PersistentQuotaGuard(path,100).remaining,99)

    def test_abandoned_reservation_holds_unused_quota(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'quota.sqlite3'; a=PersistentQuotaGuard(path,100)
            r=a.reserve('anon',80); a.charge_attempt(r,10,'test')
            b=PersistentQuotaGuard(path,100)
            self.assertEqual(b.status()['reserved_units'],70)
            self.assertEqual(b.remaining,20)
            self.assertEqual(b.spent_today,10)

    def test_persisted_receipt_and_wrong_hash_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'proposals.sqlite3'; p=RecordedProvider(FIXTURES)
            a=ToolRegistry(p,proposal_store=PersistentProposalStore(path),approval=lambda _:True)
            args=plan(a); first=a.dispatch('create_playlist',args)
            self.assertTrue(first.ok,first.error)
            b=ToolRegistry(p,proposal_store=PersistentProposalStore(path),approval=lambda _:False)
            with patch.object(p,'create_playlist') as write:
                repeated=b.dispatch('create_playlist',args)
                self.assertTrue(repeated.ok,repeated.error)
                self.assertEqual(repeated.data['playlist_id'],first.data['playlist_id'])
                self.assertEqual(repeated.quota.spent,0)
                bad=b.dispatch('create_playlist',dict(args,confirmation_token='invalid'))
                self.assertEqual(bad.error.code.value,'PROPOSAL_INVALID')
                write.assert_not_called()

    def test_write_claim_is_atomic_and_blocks_ambiguous_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'proposals.sqlite3'; a=PersistentProposalStore(path); b=PersistentProposalStore(path)
            args=plan(ToolRegistry(RecordedProvider(FIXTURES),proposal_store=a))
            self.assertTrue(a.claim_write(args['proposal_id'],'anon',args['confirmation_token']))
            with self.assertRaisesRegex(ValueError,'PROPOSAL_INVALID'):
                b.claim_write(args['proposal_id'],'anon',args['confirmation_token'])
            with self.assertRaisesRegex(ValueError,'PROPOSAL_INVALID'):
                b.ensure_claim_available(args['proposal_id'],'anon')
            self.assertIsNone(b.get(args['proposal_id'],'another-user'))


class AuthAndApprovalTests(unittest.TestCase):
    def test_token_refresh_is_persisted_and_uses_fixed_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'client.json'; path.write_text(json.dumps({'installed':{'client_id':'fixture-client','client_secret':'fixture-value'}}))
            store=TokenStore(Path(tmp)/'tokens.json')
            old=TokenRecord(access_token='old-access',refresh_token='old-refresh',scopes=[READ_SCOPE],issued_at=NOW-timedelta(days=1),expires_in=1,client_secrets_path=str(path),authorization_id='fixture-session')
            store.save_token('anon',old)
            with patch('yt_mcp.auth.refresh.httpx.post',return_value=httpx.Response(200,json={'access_token':'new-access','expires_in':3600})) as post:
                result=refresh_access_token(old,store)
            self.assertEqual(post.call_args.args[0],'https://oauth2.googleapis.com/token')
            self.assertEqual(result.access_token,'new-access')
            self.assertEqual(result.session_id(),old.session_id())
            self.assertEqual(TokenStore(store.storage_path).get_token('anon').access_token,'new-access')
            self.assertNotIn('new-access',repr(result))

    def test_refresh_failure_is_sanitized(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'client.json'; path.write_text(json.dumps({'installed':{'client_id':'fixture-client','client_secret':'fixture-value'}}))
            store=TokenStore(Path(tmp)/'tokens.json')
            record=TokenRecord(access_token='expired',refresh_token='refresh',scopes=[READ_SCOPE],issued_at=NOW-timedelta(days=1),expires_in=0,client_secrets_path=str(path))
            store.save_token('anon',record)
            with patch('yt_mcp.auth.refresh.httpx.post',return_value=httpx.Response(400,json={'error':'sensitive error'})):
                with self.assertRaisesRegex(RuntimeError,'AUTH_EXPIRED') as cm:
                    refresh_access_token(record,store)
            self.assertNotIn('sensitive error',str(cm.exception))

    def test_terminal_no_tty_fails_closed(self):
        r=ToolRegistry(RecordedProvider(FIXTURES)); args=plan(r)
        proposal=r.proposal_store.get(args['proposal_id'],'anon')
        with patch('builtins.open',side_effect=OSError('no terminal')):
            self.assertFalse(terminal_approval(proposal))
        with patch.dict('os.environ',{'YT_APPROVAL_UI':'unknown'}):
            self.assertFalse(local_approval(proposal))

    def test_desktop_no_gui_fails_closed(self):
        r=ToolRegistry(RecordedProvider(FIXTURES)); args=plan(r)
        proposal=r.proposal_store.get(args['proposal_id'],'anon')
        with patch.dict('sys.modules',{'tkinter':None}):
            self.assertFalse(desktop_approval(proposal))
        expired=proposal.model_copy(update={'expires_at':datetime.now(timezone.utc)-timedelta(seconds=1)})
        self.assertFalse(desktop_approval(expired))


if __name__=='__main__':
    unittest.main()
