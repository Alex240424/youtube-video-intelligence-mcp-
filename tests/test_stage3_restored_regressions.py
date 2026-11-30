"""Offline regression coverage for protections restored after Stage 3 integration."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
import json

import httpx
import pytest

from yt_mcp.auth.refresh import refresh_access_token
from yt_mcp.auth.scope_manager import READ_SCOPE, WRITE_SCOPE, has_sufficient_scopes
from yt_mcp.auth.token_store import TokenRecord, TokenStore
from yt_mcp.models.user_item import UserItem
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.providers.live import YouTubeProvider, BASE_URL
from yt_mcp.services.quota_guard import QuotaGuard
from yt_mcp.services.persistent_quota import PersistentQuotaGuard
from yt_mcp.services.engagement import analyze_engagement_service
from yt_mcp.services.recommendation import recommend_videos_service
from yt_mcp.services.similar_channels import find_similar_channels_service
from yt_mcp.services.similar_videos import find_similar_videos_service

FIXTURES = Path(__file__).resolve().parent / 'fixtures'


def test_stale_refresh_cannot_overwrite_newer_authorization(tmp_path):
    path = tmp_path / 'tokens.json'
    client = tmp_path / 'client.json'
    client.write_text(json.dumps({'installed': {'client_id': 'synthetic-client', 'client_secret': 'synthetic-secret'}}), encoding='utf-8')
    old = TokenRecord(access_token='old-synthetic-access', refresh_token='old-synthetic-refresh', scopes=[READ_SCOPE], issued_at=datetime.now(timezone.utc)-timedelta(hours=2), client_secrets_path=str(client), authorization_id='old-session')
    new = TokenRecord(access_token='new-synthetic-access', scopes=[READ_SCOPE], authorization_id='new-session')
    store = TokenStore(path)
    store.save_token('anon', old)
    def mock_refresh(*args, **kwargs):
        TokenStore(path).save_token('anon', new)
        return httpx.Response(200, json={'access_token': 'stale-result', 'expires_in': 3600})
    with patch('yt_mcp.auth.refresh.httpx.post', side_effect=mock_refresh):
        with pytest.raises(RuntimeError, match='AUTH_EXPIRED'):
            refresh_access_token(old, store)
    assert TokenStore(path).get_token('anon') == new


def test_two_store_instances_preserve_namespaces(tmp_path):
    a, b = TokenStore(tmp_path/'tokens.json'), TokenStore(tmp_path/'tokens.json')
    rec = TokenRecord(access_token='synthetic-access', scopes=[READ_SCOPE])
    a.save_token('a', rec)
    b.save_token('b', rec)
    assert a.get_token('a') == rec and a.get_token('b') == rec
    a.revoke_token('a')
    assert b.get_token('a') is None and b.get_token('b') == rec


def test_mutated_reservation_does_not_expand_budget():
    g = QuotaGuard(daily_budget=10)
    r = g.reserve('a', 8)
    r.units = 1
    assert g.remaining == 2
    with pytest.raises(RuntimeError, match='BUDGET_INSUFFICIENT'):
        g.reserve('b', 8)
    with pytest.raises(ValueError):
        g.release(r)
    r.units = 8
    g.release(r)
    assert g.remaining == 10


def test_commit_over_reservation_rejected():
    g = QuotaGuard(daily_budget=10)
    r = g.reserve('a', 2)
    with pytest.raises(ValueError):
        g.commit(r, 9)
    assert g.spent_today == 0 and g.remaining == 8
    g.commit(r, 1)
    assert g.remaining == 9


@pytest.mark.parametrize('field,value', [('units', 1), ('user_ns', 'b')])
def test_persistent_guard_rejects_mutated_reservation(tmp_path, field, value):
    g = PersistentQuotaGuard(tmp_path/'quota.sqlite3', daily_budget=10)
    r = g.reserve('a', 8)
    original = getattr(r, field)
    setattr(r, field, value)
    with pytest.raises(RuntimeError):
        g.charge_attempt(r, 1, 'synthetic')
    with pytest.raises(ValueError):
        g.commit(r, 0)
    with pytest.raises(ValueError):
        g.release(r)
    assert g.remaining == 2
    setattr(r, field, original)
    g.charge_attempt(r, 1, 'synthetic', action='list')
    g.commit(r, 1)
    assert g.remaining == 9


def test_scope_hierarchy():
    assert has_sufficient_scopes([WRITE_SCOPE], [READ_SCOPE])
    assert not has_sufficient_scopes([READ_SCOPE], [WRITE_SCOPE])
    assert not has_sufficient_scopes([], [READ_SCOPE])


def test_recorded_insert_checks_target():
    p = RecordedProvider(FIXTURES)
    with pytest.raises(ValueError):
        p.add_playlist_item('PL_nonexistent_synthetic', 'synth_vid01')
    pl = p.create_playlist('Synthetic', '').value
    p.add_playlist_item(pl.id, 'synth_vid01')
    assert p.list_playlist_items(pl.id).value[0].video_id == 'synth_vid01'


def test_user_item_validation_and_identity():
    with pytest.raises(ValueError):
        UserItem(kind='invalid_kind')
    with pytest.raises(ValueError):
        UserItem(kind='liked', channel_id='UC_synthetic')
    with pytest.raises(ValueError):
        UserItem(kind='subscription', video_id='synth_miss1')
    with pytest.raises(ValueError):
        UserItem(kind='liked')
    assert UserItem(kind='liked', video_id='synth_miss1').video_id == 'synth_miss1'
    assert UserItem(kind='subscription', channel_id='UC_synthetic').channel_id == 'UC_synthetic'
    v = RecordedProvider(FIXTURES).get_videos(['synth_vid01']).value[0]
    assert UserItem(kind='liked', video=v).video_id == v.id
    with pytest.raises(ValueError):
        UserItem(kind='liked', video=v, video_id='synth_miss1')


def test_recorded_unavailable_metadata_preserves_identity():
    p = RecordedProvider(FIXTURES)
    p._user_library = {'likes': [{'video_id':'synth_miss1','added_at':'2024-01-01T00:00:00Z'}], 'subscriptions':[{'channel_id':'UC_synthetic_missing'}], 'playlists':[{'id':'PL_synthetic','title':'Synthetic','items':['synth_miss1']}]}
    assert p.list_liked().value[0].video_id == 'synth_miss1'
    assert p.list_subscriptions().value[0].channel_id == 'UC_synthetic_missing'
    assert p.list_playlist_items('PL_synthetic').value[0].video_id == 'synth_miss1'
    data, _ = analyze_engagement_service(p)
    assert data['total_items'] == 3
    assert data['unavailable']['unavailable_videos'] == 2


def test_missing_subscriptions_cannot_satisfy_cold_start():
    p = RecordedProvider(FIXTURES)
    p._user_library = {'subscriptions':[{'channel_id':f'UC_missing_{i}'} for i in range(20)]}
    with pytest.raises(ValueError, match='NOT_ENOUGH_DATA'):
        recommend_videos_service(p)


def test_live_missing_like_ids_are_retained_or_coverage_flagged():
    def handler(req):
        if req.url.path.endswith('/playlistItems'):
            return httpx.Response(200, json={'items':[{'contentDetails':{'videoId':'abcdefghijk'}}, {'snippet':{'resourceId':{'videoId':'abcdefghijl'}}}, {}]})
        assert req.url.path.endswith('/videos')
        return httpx.Response(200, json={'items':[]})
    with httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler)) as client:
        p = YouTubeProvider(api_key='mock-key', oauth_token='mock-token', client=client)
        r = p.list_liked()
        assert [x.video_id for x in r.value] == ['abcdefghijk','abcdefghijl']
        assert all(x.video is None for x in r.value)
        assert r.truncated


class NoProvider:
    def __getattr__(self, name):
        raise AssertionError(f'Unexpected provider access: {name}')


@pytest.mark.parametrize('limit', [0,26,-1,True,2.0,'2',None])
def test_direct_service_limit_validation(limit):
    for fn, args in [(find_similar_videos_service, ('synth_vid01',)),(find_similar_channels_service, ('@syntheticedu',)),(recommend_videos_service, ())]:
        with pytest.raises(ValueError, match='INVALID_INPUT'):
            fn(NoProvider(), *args, max_results=limit)


@pytest.mark.parametrize('kwargs', [{'scope':'invalid'},{'bucket':'day'},{'period_b':{'start':'2024-01-01','end':'2025-01-01'}},{'period_a':{}},{'period_a':{'start':'2025-01-01','end':'2024-01-01'}}])
def test_direct_engagement_validation(kwargs):
    with pytest.raises(ValueError, match='INVALID_INPUT'):
        analyze_engagement_service(NoProvider(), **kwargs)


def test_previously_liked_unavailable_ids_excluded_if_metadata_reappears():
    from yt_mcp.providers.base import CallRecord, ProviderResult
    missing_like, missing_playlist = 'synth_miss1', 'synth_miss2'
    class ReappearingProvider(RecordedProvider):
        def search_videos(self, *args, **kwargs):
            video = next(iter(self._videos.values()))
            for vid in (missing_like, missing_playlist):
                self._videos[vid] = video.model_copy(update={'id':vid})
            self.discovered = True
            return ProviderResult(value=[missing_like, missing_playlist], calls=[CallRecord('search.list',100)])
        def get_videos(self, ids):
            if getattr(self, 'discovered', False):
                assert not set(ids) & {missing_like, missing_playlist}
            return super().get_videos(ids)
    p = ReappearingProvider(FIXTURES/'rich')
    p._user_library['likes'].append({'video_id':missing_like,'added_at':'2024-01-01T00:00:00Z'})
    p._user_library['playlists'][0]['items'].append(missing_playlist)
    result, _ = recommend_videos_service(p,25)
    assert p.discovered
    assert not {r['video_id'] for r in result['results']} & {missing_like,missing_playlist}
