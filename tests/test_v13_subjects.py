"""Noisy FR-2 failure reproductions; no API credentials or live calls."""
from __future__ import annotations
import unittest
from unittest.mock import patch
from test_v121_channels import KeywordCatalog
from yt_mcp.core.channel_subjects import classify_title, supported_subjects, subject_queries, topic_match
from yt_mcp.services.similar_channels import subject_terms
from yt_mcp.providers.base import ProviderResult, CallRecord
from yt_mcp.tools.registry import ToolRegistry


def noisy_math_catalog():
    p = KeywordCatalog()
    seed = p.add_channel('seed', '3Indigo1Copper', 'Visual mathematics. Summer mathematics exposition. Indigo Copper, 3i1c.', ('https://en.wikipedia.org/wiki/Knowledge',))
    tags = ('3i1c', '3copper1indigo', 'summer mathematics', 'puzzle', 'solution', 'ben', 'result', 'shorts')
    # Recreate the observed failure pattern: creator alias in every tag,
    # seasonal event, generic puzzle titles, and varying technical subjects.
    for i in range(150):
        titles = ['Summer mathematics exposition results', 'Can you solve this puzzle?',
                  'What are eigenvectors and eigenvalues?', 'A geometric view of determinants',
                  'An integral with a surprising answer', 'Fourier transform intuition',
                  'Random variables and probability', 'Bayes theorem', 'Neural networks and backpropagation',
                  'Why do we see prime numbers?', 'A chessboard puzzle', 'What is information theory?']
        p.add_video(seed, titles[i % len(titles)], tags=tags)
    good = set()
    for key, name, titles in [
        ('algebra','Matrix Educator',['Linear algebra matrix multiplication','Linear algebra vector space','Linear algebra matrices']),
        ('calc','Calculus Educator',['Calculus derivatives','Calculus integrals','Calculus differential equations']),
        ('prob','Statistics Educator',['Probability random variables','Probability Bayes theorem','Probability expected value']),
        ('nn','Computing Educator',['Neural networks deep learning','Neural networks backpropagation','Neural networks attention mechanism']),
        ('prime','Number Educator',['Number theory prime numbers','Number theory modular arithmetic','Number theory divisibility']),
        ('info','Entropy Educator',['Information theory entropy','Information theory Huffman coding','Information theory mutual information']),
    ]:
        cid = p.add_channel(key,name); good.add(cid)
        for title in titles: p.add_video(cid,title)
    bad = set()
    for key,name,titles in [
        ('puzzle','Puzzle Entertainment',['Puzzle trick','Puzzle solution','Amazing puzzle result']),
        ('brand','3Copper1Indigo Fan',['3i1c highlights','3copper1indigo fan clips','Summer exposition short']),
        ('kids','Preschool Puzzles',['Mathematics for toddlers','Mathematics counting for toddlers','Mathematics preschool song']),
        ('tagspam','General Cooking',['Sourdough bread recipe','Pasta recipe','Cooking a curry']),
    ]:
        cid=p.add_channel(key,name); bad.add(cid)
        for title in titles: p.add_video(cid,title,tags=tags+('calculus','linear algebra','neural networks'))
    return p,seed,good,bad


class SubjectClassifierTests(unittest.TestCase):
    def test_morphology_and_related_surface_forms(self):
        self.assertIn('linear algebra',classify_title('Eigenvectors and matrices'))
        self.assertIn('calculus',classify_title('Integrals and derivatives'))
        self.assertIn('neural networks',classify_title('Deep Learning and Neural Networks'))
        self.assertIn('baking',classify_title('Sourdough bread at home'))

    def test_generic_words_and_aliases_not_subjects(self):
        self.assertEqual(classify_title('3b1b 3brown1blue puzzle result solution summer short'),set())
        self.assertFalse({'3b1b','3brown1blue','puzzle','summer','short'} & set(subject_terms('3b1b 3brown1blue puzzle summer short')))
        self.assertIn('html5',subject_terms('HTML5'))

    def test_one_incidental_topic_does_not_activate_classifier(self):
        self.assertFalse(supported_subjects(['Quantum physics'] + ['Unknown niche title']*10))

    def test_recurring_subjects_beat_incidental_family(self):
        counts=supported_subjects(['Eigenvectors']*6+['Integrals']*5+['Probability']*4+['Information theory']*3+['Chess']+['Mathematics']*8)
        self.assertEqual(set(subject_queries(counts,4)),{'linear algebra','calculus','probability','information theory'})

    def test_same_family_match_requires_breadth(self):
        narrow=supported_subjects(['Linear algebra','Matrices'])
        self.assertEqual(topic_match('Calculus integrals',narrow)[0],0)
        broad=supported_subjects(['Linear algebra','Calculus integrals'])
        self.assertGreater(topic_match('Number theory primes',broad)[0],0)
        self.assertEqual(topic_match('Cooking pasta',broad)[0],0)


class NoisyLiveFailureTests(unittest.TestCase):
    def test_repeated_brand_and_event_tags_do_not_steal_search_slots(self):
        p,seed,good,bad=noisy_math_catalog()
        r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        d=r.data
        self.assertEqual(d['seed_profile']['classification_basis'],'title_subject_vocabulary')
        self.assertGreaterEqual(len({x['channel_id'] for x in d['results']} & good),3)
        self.assertFalse({x['channel_id'] for x in d['results']} & bad)
        self.assertFalse(set(' '.join(d['discovery_queries']).split()) & {'3i1c','3copper1indigo','summer','puzzle'})
        self.assertEqual(d['candidates_considered'],d['qualified_candidates']+d['dropped'])
        for row in d['results']:
            e=row['profile_evidence']
            self.assertTrue(e['matched_classified_subjects'])
            self.assertTrue(e['matching_upload_examples'])
            self.assertAlmostEqual(row['score'],sum(x['contribution'] for x in row['reasons']),delta=.00006)

    def test_search_result_noise_and_tag_stuffing_rejected(self):
        p,seed,good,bad=noisy_math_catalog()
        original=p.search_videos
        def noisy(q,**kwargs):
            result=original(q,**kwargs)
            noisy_ids=[v.id for v in p._videos.values() if v.channel_id in bad]
            return ProviderResult(list(dict.fromkeys(noisy_ids+result.value))[:25],result.calls)
        with patch.object(p,'search_videos',side_effect=noisy):
            r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertGreaterEqual(len({x['channel_id'] for x in r.data['results']} & good),3)
        self.assertFalse({x['channel_id'] for x in r.data['results']} & bad)
        self.assertGreater(sum(x['videos_without_topic_evidence'] for x in r.data['discovery_diagnostics']['searches']),0)

    def test_different_domains_without_math_specific_assumptions(self):
        for subject, seed_titles, good_titles, bad_titles in [
            ('baking',['Sourdough starter','Pastry dough','Bread baking'],['Baking sourdough','Baking bread','Baking croissants'],['Neural networks','Deep learning','Backpropagation']),
            ('photography',['Shutter speed and aperture','Camera lens choices','Portrait lighting'],['Photography shutter speed','Photography camera lens','Photography portrait lighting'],['Cooking recipes','Sourdough bread','Pasta']),
            ('investing',['Index funds','Portfolio diversification','Stock market'],['Investing in index funds','Investing portfolio diversification','Investing compound interest'],['Chess openings','Chess endgame','Chess tactics']),
            ('programming',['Python functions','Python lists','Programming in JavaScript'],['Programming Python','Programming JavaScript','Programming in C++'],['Watercolor painting','Oil painting','Color theory']),
        ]:
            with self.subTest(subject=subject):
                p=KeywordCatalog()
                seed=p.add_channel('seed','Synthetic Subject')
                good=p.add_channel('good','Independent Specialist')
                bad=p.add_channel('bad','Unrelated Creator')
                for cid,titles in ((seed,seed_titles),(good,good_titles),(bad,bad_titles)):
                    for title in titles:p.add_video(cid,title,tags=('3x1y','summer','puzzle'))
                r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
                self.assertTrue(r.ok,r.error)
                self.assertEqual({x['channel_id'] for x in r.data['results']},{good})
                self.assertIn(subject,r.data['discovery_queries'])

    def test_unknown_niche_retains_title_based_fallback(self):
        p=KeywordCatalog()
        seed=p.add_channel('seed','Niche Studio','Tattting bobbin lace patterns')
        good=p.add_channel('good','Craft Studio','Bobbin lace patterns')
        for cid in (seed,good):
            for title in ('Bobbin lace patterns','Bobbin lace stitches','Bobbin lace techniques'):
                p.add_video(cid,title,tags=('3x1y','puzzle','summer'))
        r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertEqual(r.data['seed_profile']['classification_basis'],'lexical_title_fallback')
        self.assertIn(good,{x['channel_id'] for x in r.data['results']})
        self.assertFalse(set(' '.join(r.data['discovery_queries']).split()) & {'3x1y','summer','puzzle'})

    def test_specific_subject_candidates_prioritized_with_noisy_broad_hits(self):
        p=KeywordCatalog()
        seed=p.add_channel('seed','Synthetic Mathematics')
        for title in ('Mathematics and linear algebra','Mathematics and calculus','Eigenvectors','Integrals','Linear algebra matrices','Calculus derivatives'):
            p.add_video(seed,title)
        good=p.add_channel('zz_good','Independent Educator')
        for title in ('Linear algebra eigenvectors','Calculus derivatives','Calculus integration'):
            p.add_video(good,title)
        bad=set()
        for i in range(24):
            cid=p.add_channel(f'noise{i:02d}','General Creator');bad.add(cid)
            for title in ('Mathematics for toddlers','Mathematics nursery song','Cooking recipes'):
                p.add_video(cid,title)
        ids=[next(v.id for v in p._videos.values() if v.channel_id==c) for c in sorted(bad)]+[next(v.id for v in p._videos.values() if v.channel_id==good)]
        with patch.object(p,'search_videos',side_effect=lambda q,**kw:ProviderResult(ids,[CallRecord('search.list',100)])):
            r=ToolRegistry(p).dispatch('find_similar_channels',{'channel':seed,'max_results':5})
        self.assertTrue(r.ok,r.error)
        self.assertEqual({x['channel_id'] for x in r.data['results']},{good})
        self.assertEqual(r.data['discovery_diagnostics']['channels_independently_sampled'],20)
        self.assertIn('insufficient_specific_subject_uploads',r.data['discovery_diagnostics']['rejection_counts'])

    def test_terminal_acceptance_report_and_protocol_version(self):
        import subprocess, sys, tempfile, json
        from pathlib import Path
        from yt_mcp import __version__
        from yt_mcp.server import SERVER_VERSION
        root=Path(__file__).resolve().parents[1]
        self.assertEqual(SERVER_VERSION,__version__)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'report.json'
            proc=subprocess.run([sys.executable,str(root/'scripts/fr2_acceptance.py'),'--channel','@syntheticedu','--output',str(path)],cwd=root,capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            report=json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(report['provider'],'recorded')
            self.assertEqual(report['serverInfo']['version'],__version__)
            self.assertTrue(report['result']['ok'])
            self.assertIn('Manual relevance evaluation',proc.stdout)
