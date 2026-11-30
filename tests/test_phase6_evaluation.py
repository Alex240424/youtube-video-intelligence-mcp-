"""Canonical Phase 6 evaluation correctness, not machine-dependent speed assertions."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import httpx
from yt_mcp.server import MCPServer
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.tools.registry import ToolRegistry
from yt_mcp.config import get_config
from test_live_repair_regressions import mock_provider

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from phase6_benchmark import invoke, percentile95, summarize, reserve_bound
from phase6_ranking import metrics, evaluate as ranking_evaluate
from phase6_concurrency import evaluate as concurrency_evaluate

class EvaluationTests(unittest.TestCase):
    def test_fixed_k_and_returned_precision_distinct(self):
        r=metrics(['a','b'],{'a':True,'b':False},5)
        self.assertEqual(r['precision_at_k'],.2)
        self.assertEqual(r['precision_returned'],.5)
        self.assertEqual(r['coverage_at_k'],.4)
        self.assertIsNone(metrics([],{},5)['precision_returned'])
        self.assertEqual(metrics([],{},5)['precision_at_k'],0)

    def test_unjudged_and_duplicate_results_rejected(self):
        for ids,labels,k in [(['x'],{},5),(['a','a'],{'a':True},5),(['a','b'],{'a':True,'b':True},1)]:
            with self.assertRaises(ValueError): metrics(ids,labels,k)

    def test_nearest_rank_p95_and_error_accounting(self):
        self.assertEqual(percentile95(list(range(1,31))),29)
        rows=[dict(tool='a',cache_state='cold',latency_ms=1,ok=True,credits=1,cache_hits=0),dict(tool='a',cache_state='cold',latency_ms=99,ok=False,credits=1,cache_hits=0)]
        s=summarize(rows,{'a':10})[0]
        self.assertEqual(s['successful'],1)
        self.assertFalse(s['meets_provisional_target'])

    def test_benchmark_cache_pair_and_privacy(self):
        server=MCPServer(provider=RecordedProvider(ROOT/'tests'/'fixtures'))
        a,b=[invoke(server,'get_video_details',{'video':'synth_vid01'},i) for i in (1,2)]
        self.assertTrue(a['ok'] and b['ok'])
        self.assertEqual((a['credits'],b['credits'],b['cache_hits']),(1,0,1))
        self.assertNotIn('synth_vid01',json.dumps([a,b]))
        self.assertGreaterEqual(reserve_bound('find_similar_channels',get_config()),1)

    def test_labeled_dataset_metrics_and_abstention(self):
        data=ranking_evaluate()
        self.assertEqual(data['historical_live']['aggregate']['combined']['relevant'],13)
        self.assertEqual(data['historical_live']['aggregate']['combined']['returned'],14)
        fixture=data['fixture']['cases']
        self.assertEqual(len(fixture),6)
        self.assertTrue(all(r['negative_only_abstention_pass'] for r in fixture if r['labeled_positive_pairs']==0))
        # Do not require artificially high precision: retain measured shortcomings.
        self.assertTrue(all(0<=r['precision_at_k']<=1 for r in fixture))

    def test_scoped_concurrent_mock_sessions(self):
        report=concurrency_evaluate(rounds=3)
        self.assertEqual(report['global_credits'],8)
        self.assertTrue(report['cross_namespace_proposal_access_denied'])
        self.assertEqual(report['reservation_race']['rejected'],1)

    def test_network_timeout_retry_bounded(self):
        seen=[]
        def handler(req):
            seen.append(req)
            raise httpx.ReadTimeout('Synthetic read timeout',request=req)
        provider=mock_provider(handler)
        try:
            with patch('yt_mcp.providers.live.time.sleep'):
                r=ToolRegistry(provider).dispatch('get_video_details',{'video':'abcdefghijk'})
            self.assertEqual(r.error.code.value,'API_UNAVAILABLE')
            self.assertTrue(r.error.retryable)
            self.assertEqual(len(seen),get_config().retry.max_attempts)
            self.assertEqual(r.quota.spent,len(seen))
        finally:
            provider._client.close()
