import unittest
from unittest.mock import patch
from yt_mcp.server import MCPServer
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.quota_guard import QuotaGuard
from yt_mcp.tools.registry import ToolRegistry
from yt_mcp.config import get_config
from yt_mcp.config import config

class CanonicalRegressions(unittest.TestCase):
    def setUp(self):
        self.provider = RecordedProvider()
        self.registry = ToolRegistry(self.provider)
    def plan(self):
        r = self.registry.dispatch('plan_playlist', {'topic':'quantum','total_duration_seconds':1800,'max_video_seconds':1200})
        self.assertTrue(r.ok, r.error)
        return {'proposal_id':r.data['proposal_id'],'confirmation_token':r.data['content_hash']}
    def test_quota_before_provider(self):
        r = ToolRegistry(self.provider, QuotaGuard(1))
        with patch.object(self.provider,'get_videos', wraps=self.provider.get_videos) as call:
            result = r.dispatch('find_similar_videos', {'video':'synth_vid01'})
            self.assertEqual(result.error.code.value,'BUDGET_INSUFFICIENT')
            call.assert_not_called()
    def test_invalid_input(self):
        with patch.object(self.provider,'get_videos') as call:
            r = self.registry.dispatch('get_video_details', {'video':123})
            self.assertEqual(r.error.field,'video'); call.assert_not_called()
    def test_no_unapproved_creation(self):
        args = self.plan()
        with patch.object(self.provider,'create_playlist') as call:
            self.assertFalse(self.registry.dispatch('create_playlist',args).ok)
            call.assert_not_called()
    def test_approved_creation_and_repeat(self):
        args = self.plan(); self.registry.approval = lambda p: True
        r = self.registry.dispatch('create_playlist',args)
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data['status'],'created')
        with patch.object(self.provider,'create_playlist') as call:
            self.assertTrue(self.registry.dispatch('create_playlist',args).ok); call.assert_not_called()
    def test_write_budget(self):
        args = self.plan(); self.registry.approval = lambda p: True
        self.registry.quota_guard = QuotaGuard(1)
        with patch.object(self.provider,'get_own_channel') as call:
            self.assertEqual(self.registry.dispatch('create_playlist',args).error.code.value,'BUDGET_INSUFFICIENT'); call.assert_not_called()
    def test_engagement_playlist_metadata(self):
        r = self.registry.dispatch('analyze_engagement',{'scope':'playlists'})
        self.assertTrue(r.ok,r.error); self.assertEqual(r.data['total_items'],2)
        self.assertGreater(r.data['duration']['mean_seconds'],0)
    def test_recommendation_sources(self):
        cfg = get_config()
        with patch.object(config,'_GLOBAL_CONFIG',cfg.model_copy(update={'recommend':cfg.recommend.model_copy(update={'min_items':3})})):
            r = self.registry.dispatch('recommend_videos',{})
            self.assertTrue(r.ok,r.error); self.assertEqual(r.data['basis']['playlist_items'],2)
            self.assertFalse({'synth_vid01','synth_vid02','synth_vid03'} & {v['video_id'] for v in r.data['results']})
    def test_insufficient_data(self):
        self.assertEqual(self.registry.dispatch('recommend_videos',{}).error.code.value,'NOT_ENOUGH_DATA')
    def test_channels(self):
        self.assertTrue(self.registry.dispatch('find_similar_channels',{'channel':'@syntheticedu'}).ok)
    def test_notification_and_resource_path(self):
        s = MCPServer(provider=self.provider)
        self.assertIsNone(s.handle_jsonrpc({'jsonrpc':'2.0','method':'notifications/initialized'}))
        self.assertIn('error',s.handle_jsonrpc({'jsonrpc':'2.0','id':1,'method':'resources/read','params':{'uri':'skill://../skills/video-to-playlist'}}))
    def test_reservations(self):
        q=QuotaGuard(10); r=q.reserve('anon',8)
        with self.assertRaises(RuntimeError): q.reserve('anon',3)
        q.release(r); self.assertEqual(q.remaining,10)
