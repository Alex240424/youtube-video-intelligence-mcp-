"""Reproduce v1.1 live-quality failures with synthetic metadata only."""
from __future__ import annotations
from contextlib import redirect_stdout, closing
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import httpx
from yt_mcp.auth import cli
from yt_mcp.auth.token_store import TokenRecord, TokenStore
from yt_mcp.auth.scope_manager import READ_SCOPE
from yt_mcp.config.config import Config, QuotaConfig, QuotaCostsConfig, SimilarityWeightsConfig
from yt_mcp.core.text import build_queries, build_video_document, channel_brand_terms, topic_tokens
from yt_mcp.core.engagement import compute_engagement_summary, compare_engagement_periods
from yt_mcp.models.channel import Channel
from yt_mcp.models.video import Video
from yt_mcp.models.user_item import UserItem
from yt_mcp.providers.base import CallRecord, ProviderResult
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.providers.live import BASE_URL, YouTubeProvider
from yt_mcp.services.persistent_proposals import PersistentProposalStore
from yt_mcp.services.persistent_quota import PersistentQuotaGuard
from yt_mcp.tools.registry import ToolRegistry


BOILERPLATE = "Support this channel on Patreon. Additional funding from Amplify Partners. Highly recommend this book."
NOW = datetime(2026, 11, 26, 12, tzinfo=timezone.utc)


class NoisyCatalog(RecordedProvider):
    """Deliberately low-precision search results, as observed in v1.1."""
    def __init__(self):
        super().__init__()
        self._videos = {}
        self._channels = {}
        self._user_library = {}
        self.search_queries = []

    def add_channel(self, key, title, desc="", topics=()):
        cid = "UC_fixture_" + key
        self._channels[cid] = Channel(id=cid, title=title, description=desc, topic_keywords=topics,
                                      uploads_playlist_id="UU" + cid[2:], country="US", subscriber_count=10000)
        return cid

    def add_video(self, channel, title, desc=BOILERPLATE, tags=(), seconds=600, lang="en"):
        vid = f"fxv{len(self._videos)+1:08d}"
        self._videos[vid] = Video(id=vid, title=title, description=desc, tags=tags,
                                  channel_id=channel, channel_title=self._channels[channel].title,
                                  duration_seconds=seconds, category_id="27", language=lang)
        return vid

    def search_videos(self, query, *, max_results=25, language=None):
        self.search_queries.append(query)
        # Return noise too, ensuring filtering—not a perfect fixture search—
        # is responsible for the result quality.
        return ProviderResult(list(self._videos)[:max_results], [CallRecord("search.list", 100)])


def video_case():
    p = NoisyCatalog()
    seed_ch = p.add_channel("seed", "Synthetic Mathematics")
    other = p.add_channel("other", "Different Educator")
    seed = p.add_video(seed_ch, "But what is a neural network? | Deep learning chapter 1", seconds=1120)
    same = p.add_video(seed_ch, "Gradient descent, how neural networks learn | Deep learning chapter 2", seconds=1233)
    cross = p.add_video(other, "Neural networks and backpropagation", seconds=1000)
    noise = [p.add_video(seed_ch, title, seconds=1100) for title in (
        "Where my explanation of Grover's algorithm failed", "What was Euclid really doing?",
        "How to estimate the distance to the sun", "Language learning techniques")]
    return p, seed, {same, cross}, set(noise)


def channel_case():
    p = NoisyCatalog()
    seed = p.add_channel("seed", "3Azure1Amber", "Azure Amber are colors in the name. Mathematics, calculus, neural networks, linear algebra.", ("https://en.wikipedia.org/wiki/Knowledge",))
    good = p.add_channel("math", "Independent Educator", "Mathematics, calculus and linear algebra")
    sparse = p.add_channel("sparse", "Unnamed")
    bad = p.add_channel("music", "Azure Amber - Topic", "Music and entertainment. Azure Amber.", ("https://en.wikipedia.org/wiki/Knowledge",))
    mixed = p.add_channel("mixed", "General Clips", "Mathematics and other content")
    for title in ("Mathematics and calculus derivatives", "Neural networks and calculus", "Linear algebra and matrices", "Calculus integrals and mathematics"):
        p.add_video(seed, title)
    for title in ("Calculus derivatives and mathematics", "Calculus integrals and linear algebra", "Linear algebra and matrices"):
        p.add_video(good, title)
    for title in ("Neural networks and linear algebra", "Mathematics and calculus examples"):
        p.add_video(sparse, title)
    p.add_video(bad, "Azure Amber music song")
    p.add_video(bad, "Azure Amber instrumental")
    p.add_video(mixed, "Mathematics and calculus introduction")
    for i in range(9):
        p.add_video(mixed, f"Cooking sourdough bread recipe {i}")
    return p, seed, {good, sparse}, {bad, mixed}


class VideoRankingTests(unittest.TestCase):
    def test_no_tags_compact_queries(self):
        self.assertEqual(build_queries("But what is a neural network? | Deep learning chapter 1", ()), ["neural network", "deep learning"])

    def test_promotional_overlap_does_not_qualify(self):
        p, seed, relevant, noise = video_case()
        r = ToolRegistry(p).dispatch("find_similar_videos", {"video":seed,"max_results":5})
        self.assertTrue(r.ok,r.error)
        got = {row["video_id"] for row in r.data["results"]}
        self.assertEqual(got, relevant)
        self.assertFalse(got & noise)
        self.assertEqual(r.data["qualified_candidates"], 2)
        self.assertEqual(r.data["dropped"], len(noise))
        self.assertEqual(len(p.search_queries), 2)

    def test_explanations_are_topic_based_and_complete(self):
        p, seed, _, _ = video_case()
        r = ToolRegistry(p).dispatch("find_similar_videos", {"video":seed})
        for row in r.data["results"]:
            self.assertAlmostEqual(row["score"], sum(s["contribution"] for s in row["reasons"]), delta=.00006)
            terms = next(s["shared_terms"] for s in row["reasons"] if s["signal"] == "text")
            self.assertTrue({"neural", "network"} <= set(terms))
            self.assertFalse({"book","amplify","partner","funding"} & set(terms))

    def test_sparse_metadata_description_fallback(self):
        doc = build_video_document("Introduction", (), "Neural networks and gradient descent. Support this channel on Patreon.")
        self.assertIn("neural", doc)
        self.assertNotIn("patreon",doc)
        p = NoisyCatalog(); ch = p.add_channel("s", "Synthetic")
        seed = p.add_video(ch, "Introduction", "Neural networks and gradient descent.")
        other = p.add_video(ch, "Neural networks and gradient descent")
        r = ToolRegistry(p).dispatch("find_similar_videos", {"video":seed})
        self.assertTrue(r.ok,r.error)
        self.assertEqual([v["video_id"] for v in r.data["results"]], [other])

    def test_real_subject_tokens_with_digits_and_programming_languages(self):
        self.assertTrue({"3d","gpt4","cpp","csharp"} <= set(topic_tokens("3D GPT4 C++ C#")))

    def test_no_relevant_candidates_is_empty_not_fabricated(self):
        p, seed, relevant, _ = video_case()
        for vid in relevant: del p._videos[vid]
        r = ToolRegistry(p).dispatch("find_similar_videos", {"video":seed,"max_results":5})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data["results"], [])


class ChannelRankingTests(unittest.TestCase):
    def test_brand_split(self):
        self.assertTrue({"azure","amber"} <= channel_brand_terms("3Azure1Amber"))

    def test_discovery_ignores_name_and_broad_topic_labels(self):
        p, seed, _, _ = channel_case()
        with patch.object(p, "search_channels", side_effect=AssertionError("Do not search by channel name")):
            r = ToolRegistry(p).dispatch("find_similar_channels", {"channel":seed,"max_results":5})
        self.assertTrue(r.ok,r.error)
        self.assertTrue(p.search_queries)
        self.assertLessEqual(len(p.search_queries),Config().channels.max_searches)
        self.assertFalse({"azure","amber","knowledge"} & set(" ".join(p.search_queries).split()))

    def test_content_profiles_reject_name_matches_and_incidental_upload(self):
        p, seed, relevant, noise = channel_case()
        r = ToolRegistry(p).dispatch("find_similar_channels", {"channel":seed,"max_results":5})
        self.assertTrue(r.ok,r.error)
        got = {c["channel_id"] for c in r.data["results"]}
        self.assertEqual(got,relevant)
        self.assertFalse(got & noise)
        for c in r.data["results"]:
            self.assertEqual(c["profile_evidence"]["basis"], "sampled_uploads")
            self.assertGreaterEqual(c["profile_evidence"]["overlap_fraction"], .25)
            self.assertAlmostEqual(c["score"],sum(s["contribution"] for s in c["reasons"]),delta=.00006)

    def test_no_usable_channel_metadata_is_error(self):
        p = NoisyCatalog(); seed = p.add_channel("empty","3Azure1Amber","Azure Amber",("https://en.wikipedia.org/wiki/Knowledge",))
        r = ToolRegistry(p).dispatch("find_similar_channels", {"channel":seed})
        self.assertFalse(r.ok)
        self.assertEqual(r.error.code.value,"NOT_ENOUGH_DATA")


class PlaylistRelevanceTests(unittest.TestCase):
    def catalog(self):
        p=NoisyCatalog(); ch=p.add_channel("a","Synthetic Tutor")
        relevant = {p.add_video(ch,"Machine learning regression concepts",seconds=600),
                    p.add_video(ch,"Machine learning classification algorithms",seconds=600),
                    p.add_video(ch,"Machine learning model evaluation",seconds=600)}
        noise = {p.add_video(ch,"How I'd Learn Machine Learning (If I Was Starting Over)",seconds=900),
                 p.add_video(ch,"Learn Machine Learning Like a GENIUS and Not Waste Time",seconds=900),
                 p.add_video(ch,"Google's AI Course for Beginners",tags=("machine learning",),seconds=600),
                 p.add_video(ch,"Language learning concepts",seconds=600)}
        return p,relevant,noise

    def test_learning_roadmaps_and_broad_ai_do_not_fill_concept_plan(self):
        p,relevant,noise=self.catalog(); registry=ToolRegistry(p)
        r=registry.dispatch("plan_playlist",{"topic":"Machine learning for beginners","total_duration_seconds":1800,"max_video_seconds":1200,"min_video_seconds":120,"language":"en"})
        self.assertTrue(r.ok,r.error)
        self.assertEqual({v["id"] for v in r.data["videos"]},relevant)
        self.assertFalse(noise & {v["id"] for v in r.data["videos"]})
        self.assertEqual(r.data["total_seconds"],1800)
        self.assertTrue(r.data["constraint_report"]["total_seconds"]["met"])
        self.assertEqual(r.data["constraint_report"]["topic"]["excluded_study_roadmaps"],2)

    def test_explicit_roadmap_request_is_not_globally_prohibited(self):
        p=NoisyCatalog(); ch=p.add_channel("a","Synthetic Tutor")
        vid=p.add_video(ch,"Machine learning roadmap for beginners",seconds=600)
        r=ToolRegistry(p).dispatch("plan_playlist",{"topic":"machine learning roadmap","total_duration_seconds":600,"max_video_seconds":1200})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data["videos"][0]["id"],vid)

    def test_topic_shortfall_is_not_silently_relaxed_or_written(self):
        p,relevant,_=self.catalog()
        for vid in sorted(relevant)[1:]: del p._videos[vid]
        registry=ToolRegistry(p,approval=lambda _: self.fail("Must not ask for approval on unmet constraints"))
        r=registry.dispatch("plan_playlist",{"topic":"machine learning for beginners","total_duration_seconds":1800,"max_video_seconds":1200})
        self.assertTrue(r.ok,r.error)
        self.assertFalse(r.data["constraint_report"]["total_seconds"]["met"])
        with patch.object(p,"create_playlist") as write:
            result=registry.dispatch("create_playlist",{"proposal_id":r.data["proposal_id"],"confirmation_token":r.data["content_hash"]})
            self.assertFalse(result.ok)
            self.assertEqual(result.error.code.value,"CONSTRAINTS_UNSATISFIABLE")
            self.assertEqual(result.quota.spent,0)
            write.assert_not_called()

    def test_topic_without_subject_rejected_before_network(self):
        p=NoisyCatalog()
        r=ToolRegistry(p).dispatch("plan_playlist",{"topic":"tutorial for beginners","total_duration_seconds":600,"max_video_seconds":600})
        self.assertFalse(r.ok)
        self.assertEqual(r.error.field,"topic")
        self.assertEqual(p.search_queries,[])


class ReportingAndStateTests(unittest.TestCase):
    def test_repeat_receipt_uses_consistent_message_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"proposals.sqlite3"
            p=RecordedProvider(); a=ToolRegistry(p,proposal_store=PersistentProposalStore(path),approval=lambda _:True)
            plan=a.dispatch("plan_playlist",{"topic":"quantum","total_duration_seconds":1800,"max_video_seconds":1200})
            self.assertTrue(plan.ok,plan.error)
            args={"proposal_id":plan.data["proposal_id"],"confirmation_token":plan.data["content_hash"]}
            first=a.dispatch("create_playlist",args); self.assertTrue(first.ok,first.error)
            b=ToolRegistry(p,proposal_store=PersistentProposalStore(path),approval=lambda _:self.fail("No second approval"))
            with patch.object(p,"create_playlist") as write:
                r=b.dispatch("create_playlist",args)
                self.assertTrue(r.ok,r.error)
                self.assertEqual(r.data["playlist_id"],first.data["playlist_id"])
                self.assertTrue(r.data["idempotent"])
                self.assertEqual(r.text,"Playlist already created (idempotent).")
                self.assertEqual(r.quota.spent,0);write.assert_not_called()

    def test_legacy_quota_db_is_migrated_without_reset_or_invented_classification(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"quota.sqlite3"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE charges (id INTEGER PRIMARY KEY, day TEXT NOT NULL, timestamp TEXT NOT NULL, tool TEXT NOT NULL, units INTEGER NOT NULL, user_ns TEXT NOT NULL)")
                db.execute("INSERT INTO charges(day,timestamp,tool,units,user_ns) VALUES(?,?,?,?,?)",("2026-11-26",NOW.isoformat(),"find_similar_videos",100,"anon"))
            q=PersistentQuotaGuard(path,clock=lambda:NOW)
            self.assertEqual(q.spent_today,100)
            self.assertEqual(q.status()["local_classified_http_attempts"]["legacy_unclassified_attempts"],1)
            r=q.reserve("anon",151)
            for units,action in ((100,"search"),(1,"list"),(50,"insert")):
                q.charge_attempt(r,units,"fixture",action=action)
            q.commit(r,151)
            st=PersistentQuotaGuard(path,clock=lambda:NOW).status()
            self.assertEqual(st["spent_today"],251)
            self.assertEqual(st["remaining"],9749)
            self.assertEqual(st["local_classified_http_attempts"],{"search_calls":1,"general_units_estimate":51,"legacy_unclassified_attempts":1,"complete_for_local_ledger":False})
            self.assertEqual(st["google_default_quota_reference"]["search"],1)
            self.assertEqual(st["guard_costs"]["search"],100)

    def test_conservative_quota_weights_cannot_underreserve(self):
        with self.assertRaises(ValueError): QuotaConfig(costs=QuotaCostsConfig(search=1))
        self.assertEqual(QuotaConfig().google_reference.search_calls_daily,100)

    def test_negative_scoring_weights_rejected(self):
        with self.assertRaises(ValueError): SimilarityWeightsConfig(text=1.1,category=-.1,channel=0,duration=0,language=0)

    def test_empty_playlist_result_shape(self):
        p=NoisyCatalog(); ch=p.add_channel("empty","Empty Catalog")
        r=ToolRegistry(p).dispatch("analyze_playlist",{"playlist_id":"UU"+ch[2:]})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data["video_count"],0)
        self.assertFalse(r.data["truncated"])
        self.assertIsNone(r.data["duration_spread"]["mean_seconds"])
        self.assertEqual(r.data["unavailable_video_count"],0)

    def test_period_delta_uses_unrounded_counts(self):
        # 5/12 -> 13/23 is +14.855... pp; round only once (14.9).
        p=NoisyCatalog(); ch=p.add_channel("a","Synthetic")
        a=p.add_video(ch,"A"); b=p.add_video(ch,"B")
        va=p._videos[a].model_copy(update={"category_id":"10"}); vb=p._videos[b].model_copy(update={"category_id":"22"})
        def summary(n,m):
            return compute_engagement_summary([UserItem(kind="liked",video=v,added_at=NOW) for v in [va]*n+[vb]*m],"all","month",NOW)
        delta=compare_engagement_periods(summary(5,7),summary(13,10))
        self.assertEqual(delta["category_share_deltas"]["10"],14.9)


class OAuthDiagnosticsTests(unittest.TestCase):
    def test_token_status_reports_only_timing(self):
        record=TokenRecord(access_token="fixture-private-access",refresh_token="fixture-private-refresh",scopes=[READ_SCOPE],issued_at=NOW-timedelta(hours=2),expires_in=3600)
        public=record.public_timing(NOW)
        self.assertTrue(public["locally_expired"])
        self.assertTrue(public["refresh_token_available"])
        self.assertEqual(public["remaining_seconds"],0)
        with tempfile.TemporaryDirectory() as tmp:
            store=TokenStore(Path(tmp)/"tokens.json");store.save_token("anon",record)
            out=io.StringIO()
            with patch("yt_mcp.auth.cli.TokenStore",return_value=store),patch("sys.argv",["auth","--status"]),redirect_stdout(out):
                cli.main()
            self.assertIn("EXPIRED",out.getvalue())
            self.assertNotIn(record.access_token,out.getvalue())
            self.assertNotIn(record.refresh_token,out.getvalue())

    def test_authenticated_library_call_refreshes_expired_token_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"client.json";path.write_text(json.dumps({"installed":{"client_id":"fixture-id",'client_secret':'fixture-value'}}))
            token_path=Path(tmp)/"tokens.json"
            store=TokenStore(token_path)
            old=TokenRecord(access_token="expired-fixture",refresh_token="refresh-fixture",scopes=[READ_SCOPE],issued_at=datetime.now(timezone.utc)-timedelta(hours=2),expires_in=3600,client_secrets_path=str(path),authorization_id="stable-fixture")
            store.save_token("anon",old)
            def handler(req):
                self.assertEqual(req.headers["Authorization"],"Bearer fresh-fixture")
                self.assertEqual(req.url.path,"/youtube/v3/subscriptions")
                return httpx.Response(200,json={"items":[{"snippet":{"title":"Synthetic Channel","resourceId":{"channelId":"UC_fixture"},"publishedAt":"2026-01-01T00:00:00Z"}}]})
            with patch("yt_mcp.providers.live.TokenStore",side_effect=lambda:TokenStore(token_path)),patch("yt_mcp.auth.refresh.TokenStore",side_effect=lambda:TokenStore(token_path)),patch("yt_mcp.auth.refresh.httpx.post",return_value=httpx.Response(200,json={"access_token":"fresh-fixture","expires_in":3600})) as refresh:
                p=YouTubeProvider(api_key="fixture-key",client=httpx.Client(base_url=BASE_URL,transport=httpx.MockTransport(handler)))
                r=ToolRegistry(p).dispatch("analyze_engagement",{"scope":"subscriptions"})
                self.assertTrue(r.ok,r.error)
                self.assertEqual(r.data["entry_counts"]["subscription_entries"],1)
                refresh.assert_called_once()
            new=TokenStore(token_path).get_token("anon")
            self.assertEqual(new.session_id(),old.session_id())
            self.assertGreater(new.issued_at,old.issued_at)
            self.assertFalse(new.is_expired())


if __name__ == "__main__":
    unittest.main()
