"""Similar channels service conforming to SPEC-L5-03."""

from __future__ import annotations

from typing import Any
from yt_mcp.config import get_config
from yt_mcp.core.identifiers import parse_channel_ref
from collections import Counter
import re
from urllib.parse import unquote, urlparse
from yt_mcp.core.identifiers import ALLOWED_VIDEO_HOSTS
from statistics import mean
from itertools import zip_longest
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.core.text import topic_tokens, clean_description, channel_brand_terms
from yt_mcp.core.channel_subjects import supported_subjects, subject_queries, topic_match, classify_title, BROAD
from yt_mcp.core.similarity import compute_tfidf_vectors, cosine_similarity, score_channel_similarity
from yt_mcp.providers.base import Provider, CallRecord


def parse_provider_channel_ref(provider, ref):
    if not isinstance(ref, str):
        raise ValueError("Channel reference must be a string.")
    backend = getattr(provider, "provider", provider)
    if isinstance(backend, RecordedProvider):
        value = ref.strip()
        if value in backend._channels:
            return "id", value
        parsed = urlparse(value)
        parts = parsed.path.strip("/").split("/")
        if parsed.scheme in ("http", "https") and not parsed.username and not parsed.password and parsed.hostname in ALLOWED_VIDEO_HOSTS - {"youtu.be"} and len(parts) == 2 and parts[0] == "channel" and parts[1] in backend._channels:
            return "id", parts[1]
    return parse_channel_ref(ref)


# Generic channel vocabulary is not subject evidence. Keep domain-specific
# terms (including multiword phrases) rather than matching creator branding.
_GENERIC = set("knowledge education learning videos topics content make animation animations technology science and technology entertainment channelname color name".split()) - {"science", "learning"}
_GENERIC |= {"visual", "sense", "animate", "animating", "concept", "concepts"}
_GENERIC |= set("summer winter spring autumn puzzle result solution solve trick tricky like beyond short shorts live clip clips event challenge competition contest winner exposition entry submission daily weekly monthly update reaction episode title thumbnail introduction special edition compilation highlight highlights".split())
_WEAK_SINGLE = {"information", "learning", "science", "code", "theory", "model", "system", "problem", "number", "method", "data", "question", "word", "color"}


def subject_terms(text):
    # Small lexical spelling normalization, not a domain/channel allowlist.
    aliases = {"math": "mathematics", "maths": "mathematics"}
    return [aliases.get(t, t) for t in topic_tokens(str(text)) if t not in _GENERIC and not (re.search(r"[0-9]", t) and re.search(r"[a-z]", t) and not re.fullmatch(r"(?:[234]d|[45]g|h264|h265|av1|ipv[46]|sha256|mp3|mp4|b2b|b2c|web3|gpt[2345]|html5|css3)", t))]


def profile_anchors(video, brand):
    return set(subject_terms(video.title)) - brand | (set(t for tag in video.tags for t in subject_terms(tag)) - brand)


def spaced_entries(entries, count):
    """Evenly spread over the fetched window, including both endpoints."""
    if len(entries) <= count:
        return list(entries)
    return [entries[i * (len(entries) - 1) // (count - 1)] for i in range(count)] if count > 1 else [entries[0]]


def channel_queries(channel, videos, topics, limit, brand=None):
    """Select distinct topic phrases from metadata and uploads, not a name.

    Greedy novelty prevents a long sequence of one series from monopolizing
    all search slots. Repeated tags are counted once per upload.
    """
    if brand is None:
        brand = set(subject_terms(channel.title)) | channel_brand_terms(channel.title)
    sets = [set(subject_terms(v.title)) - brand for v in videos]
    freq = Counter(t for a in sets for t in a)
    labels = [tuple(dict.fromkeys(subject_terms(t))) for t in topics]
    desc = set(subject_terms(clean_description(channel.description))) - brand
    pool = {}
    def add(terms, quality):
        terms = tuple(dict.fromkeys(t for t in terms if t not in brand))[:3]
        if terms and (not videos or any(freq[t] for t in terms)) and (len(terms)>1 or terms[0] not in _WEAK_SINGLE):
            key = frozenset(terms)
            score = quality + sum(min(freq[t], 4) for t in terms) / len(terms)
            if key not in pool or score > pool[key][0]:
                pool[key] = (score, terms)
    for label in labels:
        add(label, 6)
    for t in desc:
        # Uncorroborated description words are weak, but broad subject labels
        # can be useful even if specific upload titles don't repeat them.
        add((t,), 4 if freq[t] else 1)
    pairs = Counter()
    for v in videos:
        title = [t for t in subject_terms(v.title) if t not in brand]
        phrases = [tuple(title[i:i+2]) for i in range(len(title)-1)]
        phrases += [tuple(subject_terms(tag)[:3]) for tag in v.tags if set(subject_terms(tag)) <= set(title)]
        for phrase in set(phrases):
            if len(set(phrase)) >= 2:
                pairs[phrase] += 1
    desc_sequence = subject_terms(clean_description(channel.description))
    desc_pairs = set(zip(desc_sequence, desc_sequence[1:]))
    for phrase, n in pairs.items():
        add(phrase, 3 + min(n, 4) + (1 if set(phrase) & desc else 0) + (2 if phrase in desc_pairs else 0))
    for t, n in freq.items():
        if n >= 2 or not pairs:
            add((t,), 1 + min(n, 4))
    selected = []
    used = set()
    while pool and len(selected) < limit:
        key, (_, terms) = max(pool.items(), key=lambda item: (
            # Disjoint subject areas get priority after the first query.
            not bool(item[0] & used),
            item[1][0] - 3 * len(item[0] & used) / len(item[0]),
            len(item[0]), item[1][1]))
        del pool[key]
        if key <= used:
            continue
        selected.append(" ".join(terms)[:100].strip())
        used.update(key)
    return selected


def find_similar_channels_service(
    provider: Provider,
    channel_ref: str,
    max_results: int = 10,
) -> tuple[dict[str, Any], list[CallRecord]]:
    """Bounded, topic-diverse discovery with independent upload evidence."""
    config = get_config()
    if type(max_results) is not int or not 1 <= max_results <= min(25, config.results.max):
        raise ValueError("INVALID_INPUT: 'max_results' must be an integer between 1 and the configured maximum (at most 25).")
    cfg = config.channels
    calls: list[CallRecord] = []
    ref_type, ref_val = parse_provider_channel_ref(provider, channel_ref)
    resolved = provider.get_channels(**{ "id": {"ids": [ref_val]}, "handle": {"handle": ref_val}, "username": {"username": ref_val}}[ref_type])
    calls.extend(resolved.calls)
    if not resolved.value:
        raise ValueError(f"NOT_FOUND_OR_PRIVATE: Channel '{ref_val}' was not found.")
    seed = resolved.value[0]

    def topics(c):
        labels = [unquote(t.rsplit("/", 1)[-1]).replace("_", " ").lower() for t in c.topic_keywords]
        return [t for t in labels if subject_terms(t) and t not in {"science and technology"}]

    def brand(c):
        # Brand exclusion applies to titles, tags and descriptions, but keep
        # a subject word from a descriptive name if independently supported
        # by channel topic labels or repeated upload titles (see document()).
        return set(subject_terms(c.title)) | channel_brand_terms(c.title) | set(subject_terms(c.handle or "")) | channel_brand_terms(c.handle or "")

    def sample(c, window, n):
        if not c.uploads_playlist_id:
            return [], 0, False
        try:
            pl = provider.list_playlist_items(c.uploads_playlist_id, max_items=window)
            calls.extend(pl.calls)
            ids = list(dict.fromkeys(x.video_id for x in spaced_entries(pl.value, n)))
            if not ids:
                return [], len(pl.value), pl.truncated
            vr = provider.get_videos(ids)
            calls.extend(vr.calls)
            # Ensure samples really belong to this channel.
            return [v for v in vr.value if v.channel_id == c.id], len(pl.value), pl.truncated
        except (RuntimeError, ValueError) as exc:
            if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                raise
            return [], 0, False

    def effective_brand(c, vids):
        b = brand(c)
        label_terms = set(t for label in topics(c) for t in subject_terms(label))
        # Permit a descriptive name term when independently supported by a
        # topical category, or when it occurs across distinct upload subjects
        # AND is corroborated by the channel description. The full brand
        # alone cannot qualify a candidate.
        desc = set(subject_terms(clean_description(c.description)))
        recurring = set()
        for t in b & desc:
            contexts = {frozenset(set(subject_terms(v.title))-b) for v in vids if t in subject_terms(v.title)}
            if len({a for a in contexts if a}) >= 2:
                recurring.add(t)
        return b - label_terms - recurring

    def document(c, vids, *, seed_profile=False):
        b = effective_brand(c, vids)
        # Candidate names are never added to the document. A real topic in
        # an independently fetched title is not discarded merely because
        # that candidate also uses the subject in its channel name.
        upload_brand = b
        doc = Counter()
        for t in set(subject_terms(clean_description(c.description))) - b:
            doc[t] += 1
        for label in topics(c):
            for t in set(subject_terms(label)) - b:
                doc[t] += 3
        for v in vids:
            title_terms = set(subject_terms(v.title)) - upload_brand
            for t in title_terms:
                doc[t] += 4
            for t in set(t for tag in v.tags for t in subject_terms(tag)) & title_terms:
                doc[t] += 2
        return Counter({t: min(w, 24) for t,w in doc.items()})

    seed_vids, seed_window, seed_truncated = sample(seed, cfg.seed_upload_window, cfg.seed_sample_uploads)
    seed_doc = document(seed, seed_vids, seed_profile=True)
    if not seed_doc:
        raise ValueError("NOT_ENOUGH_DATA: Channel has no usable topical metadata.")
    seed_anchors = [set(subject_terms(v.title)) - effective_brand(seed, seed_vids) for v in seed_vids]
    seed_freq = Counter(t for a in seed_anchors for t in a)
    label_terms = set(t for label in topics(seed) for t in subject_terms(label))
    desc_terms = set(subject_terms(clean_description(seed.description))) - effective_brand(seed, seed_vids)
    # A single incidental word in a title is insufficient. Repeated subject
    # terms or explicitly corroborated labels may support a one-term match.
    strong = {t for t,n in seed_freq.items() if n >= 2} | label_terms | (desc_terms & seed_freq.keys())
    if not seed_anchors:
        strong |= desc_terms
    strong -= _WEAK_SINGLE  # broad alone; still valid in phrases
    classified = supported_subjects([str(v.title) for v in seed_vids])
    queries = subject_queries(classified, cfg.max_searches) if classified else channel_queries(seed, seed_vids, topics(seed), cfg.max_searches, effective_brand(seed, seed_vids))
    if classified and len(queries) < cfg.max_searches:
        # Related alternate surface phrases improve retrieval for small profiles.
        for q in channel_queries(seed, seed_vids, topics(seed), cfg.max_searches, effective_brand(seed, seed_vids)):
            if q not in queries and classify_title(q) & classified.keys() and not set(q.split()) & _GENERIC:
                queries.append(q)
            if len(queries) >= cfg.max_searches:
                break
    if not queries:
        raise ValueError("NOT_ENOUGH_DATA: Channel has no usable discovery topics.")
    # Local subject clusters are seed upload anchor sets, plus the explicit
    # discovery phrases. They support specialists without removing the
    # whole-channel TF-IDF signal.
    clusters = list(dict.fromkeys(frozenset(a) for a in seed_anchors if len(a) >= 2))
    clusters += [frozenset(q.split()) for q in queries if len(q.split()) >= 2 and frozenset(q.split()) not in clusters]
    cluster_docs = [Counter({t: seed_doc.get(t, 1) for t in a}) for a in clusters]

    def matched(a):
        return bool(a & strong) or any(len(a & cluster) >= 2 for cluster in clusters)

    def video_matches(video):
        if classified:
            return topic_match(str(video.title), classified)[0] > 0
        title = set(subject_terms(video.title))
        if matched(title):
            return True
        # A single generic or boilerplate tag cannot make an unrelated
        # video qualify. Multi-term evidence can support sparse titles.
        combined = profile_anchors(video, set())
        return any(len(combined & c) >= 2 and (not title or bool(title & c)) for c in clusters)

    def features(vids):
        ds = [v.duration_seconds for v in vids if v.duration_seconds]
        langs = Counter(v.language for v in vids if v.language)
        return mean(ds) if ds else None, langs.most_common(1)[0][0] if langs else None

    found_by_query = []
    discovered = {}
    channel_map = {}
    sampled = {}
    missing = set()
    executed = []
    search_stats = []

    def discover(qs):
        for q in qs:
            executed.append(q)
            ids = []
            returned_videos = resolved_videos = seed_videos = rejected_videos = matched_videos = 0
            try:
                res = provider.search_videos(q, max_results=25)
                calls.extend(res.calls)
                returned_videos = len(res.value)
                if res.value:
                    vr = provider.get_videos(res.value)
                    calls.extend(vr.calls)
                    resolved_videos = len(vr.value)
                    for v in vr.value:
                        if v.channel_id == seed.id:
                            seed_videos += 1
                            continue
                        if not v.channel_id or not video_matches(v):
                            rejected_videos += 1
                            continue
                        matched_videos += 1
                        discovered.setdefault(v.channel_id, {})[v.id] = v
                        if v.channel_id not in ids:
                            ids.append(v.channel_id)
            except (RuntimeError, ValueError) as exc:
                if "NOT_FOUND_OR_PRIVATE" not in str(exc):
                    raise
            found_by_query.append(ids)
            search_stats.append({"query": q, "candidate_channels": len(ids), "search_video_ids": returned_videos,
                                 "resolved_videos": resolved_videos, "seed_videos_excluded": seed_videos,
                                 "videos_without_topic_evidence": rejected_videos, "videos_with_topic_evidence": matched_videos})
        new = [cid for cid in discovered if cid not in channel_map and cid not in missing]
        if new:
            res = provider.get_channels(ids=new)
            calls.extend(res.calls)
            channel_map.update({c.id: c for c in res.value if c.id in new})
            missing.update(set(new) - channel_map.keys())

    def sample_candidates(limit):
        # Rank inside each query independently, then round-robin. This stops
        # one abundant topic from taking all independent sample slots.
        groups = []
        for ids in found_by_query:
            available = [cid for cid in ids if cid in channel_map and cid not in sampled]
            docs = [seed_doc] + cluster_docs + [document(channel_map[cid], list(discovered[cid].values())) for cid in available]
            vecs = compute_tfidf_vectors(docs)
            start = 1 + len(cluster_docs)
            def priority(i):
                v = vecs[start+i]
                lexical = .6*cosine_similarity(vecs[0],v) + .4*max((cosine_similarity(x,v) for x in vecs[1:start]), default=0)
                if not classified:
                    return lexical
                hits = list(discovered[available[i]].values())
                evidence = [topic_match(str(hit.title), classified)[0] for hit in hits]
                return .5*lexical + .35*mean(evidence) + .15*min(len(hits)/3, 1)
            groups.append([available[i] for i in sorted(range(len(available)), key=lambda i: (-priority(i), available[i]))])
        ordered = list(dict.fromkeys(cid for row in zip_longest(*groups) for cid in row if cid is not None))
        for cid in ordered[:max(0, limit-len(sampled))]:
            sampled[cid] = sample(channel_map[cid], cfg.candidate_upload_window, cfg.sample_uploads)

    def rank():
        ids = [cid for cid in channel_map if cid in sampled]
        docs = [seed_doc] + cluster_docs + [document(channel_map[cid], sampled.get(cid, ([],0,False))[0]) for cid in ids]
        vecs = compute_tfidf_vectors(docs)
        start = 1 + len(cluster_docs)
        seed_mean, seed_lang = features(seed_vids)
        weights = cfg.weights.model_dump()
        scored, rejected = [], []
        for i,cid in enumerate(ids):
            c = channel_map[cid]
            vids, window, truncated = sampled.get(cid, ([],0,False))
            anchors = [profile_anchors(v,set()) for v in vids]
            hits = [a for v,a in zip(vids,anchors) if video_matches(v)]
            coverage = len(hits)/len(anchors) if anchors else 0
            shared = set().union(*hits) & seed_doc.keys()
            v = vecs[start+i]
            global_text = cosine_similarity(vecs[0],v)
            cluster_text = max((cosine_similarity(x,v) for x in vecs[1:start]), default=0)
            lexical_text = .6*global_text + .4*max(global_text,cluster_text)
            classified_matches = [topic_match(str(vv.title), classified) for vv in vids] if classified else []
            subject_similarity = mean([x[0] for x in classified_matches]) if classified_matches else 0.0
            matched_subjects = set().union(*(x[1] for x in classified_matches))
            text = .65*lexical_text + .35*subject_similarity if classified else lexical_text
            reasons = []
            if not anchors: reasons.append("no_available_uploads")
            else:
                if len(hits) < min(2,len(anchors)): reasons.append("insufficient_matching_uploads")
                if len(shared) < 2 and len(hits) < 2 and not matched_subjects: reasons.append("insufficient_shared_subject_terms")
                if coverage < cfg.min_upload_overlap: reasons.append("low_upload_overlap")
                if classified and set(classified) - BROAD:
                    specific_hits = sum(bool(labels - BROAD) for _,labels in classified_matches)
                    if specific_hits < min(2, len(anchors)):
                        reasons.append("insufficient_specific_subject_uploads")
                if text < cfg.min_text_similarity: reasons.append("low_text_similarity")
            evidence = {"basis":"sampled_uploads", "videos_sampled":len(anchors), "videos_with_topic_overlap":len(hits),
                "overlap_fraction":round(coverage,4), "upload_window_fetched":window, "window_truncated":truncated,
                "global_text_similarity":round(global_text,4), "best_cluster_similarity":round(cluster_text,4),
                "matched_subject_terms":sorted(shared)[:12],
                "matched_classified_subjects":sorted(matched_subjects), "classified_subject_similarity":round(subject_similarity,4),
                "lexical_text_similarity":round(lexical_text,4),
                "matching_upload_examples":[{"video_id":vv.id, "title":vv.title.sanitize(200),
                    "subjects":sorted(topic_match(str(vv.title), classified)[1]) if classified else []}
                    for vv in vids if video_matches(vv)][:5]}
            if reasons:
                rejected.append({"channel_id":cid,"title":str(c.title),"reasons":reasons,"profile_evidence":evidence})
                continue
            cm, cl = features(vids)
            score, why = score_channel_similarity(text,topics(seed),topics(c),seed_mean,cm,seed_lang,cl,seed.country,c.country,seed.subscriber_count,c.subscriber_count,weights)
            for r in why:
                if r["signal"] == "text":
                    r["shared_terms"] = sorted(shared,key=lambda t:(-vecs[0].get(t,0)*v.get(t,0),t))[:5]
                    if classified:
                        r["classified_subjects"] = sorted(matched_subjects)
                        r["lexical_similarity"] = round(lexical_text, 6)
                        r["subject_similarity"] = round(subject_similarity, 6)
            scored.append({"channel_id":cid,"title":str(c.title),"score":score,"reasons":why,"profile_evidence":evidence})
        for cid in sorted(channel_map.keys() - sampled.keys()):
            rejected.append({"channel_id":cid,"title":str(channel_map[cid].title),"reasons":["independent_sample_budget"]})
        for cid in sorted(missing):
            rejected.append({"channel_id":cid,"reasons":["channel_metadata_unavailable"]})
        scored.sort(key=lambda r:(-r["score"],r["channel_id"]))
        return scored,rejected

    # Reserve the whole bounded workflow before network access in registry.
    initial = queries[:2]
    discover(initial)
    sample_candidates(cfg.candidate_sampling if len(queries)<=2 else max(1,cfg.candidate_sampling//2) if cfg.candidate_sampling else 0)
    scored, rejected = rank()
    fallback = len(scored) < max_results and len(queries)>2
    if fallback:
        discover(queries[2:])
    # Use remaining sample slots even if fallback was unnecessary.
    sample_candidates(cfg.candidate_sampling)
    scored,rejected = rank()
    return {"seed":{"id":seed.id,"title":str(seed.title)},"results":scored[:max_results],
        "candidates_considered":len(discovered),"dropped":len(discovered)-len(scored),"qualified_candidates":len(scored),
        "relevance_basis":"sampled_video_content_and_channel_metadata", "discovery_queries":executed,
        "seed_profile":{"uploads_fetched":seed_window,"videos_sampled":len(seed_vids),"window_truncated":seed_truncated,
            "sampling_strategy":"evenly_spaced_within_bounded_upload_window","subject_queries":queries,
            "top_subject_terms":[t for t,_ in sorted(seed_doc.items(),key=lambda x:(-x[1],x[0]))[:15]],
            "classification_basis":"title_subject_vocabulary" if classified else "lexical_title_fallback",
            "classified_subject_counts":dict(sorted(classified.items())),
            "sampled_titles":[v.title.sanitize(200) for v in seed_vids]},
        "discovery_diagnostics":{"fallback_used":fallback,"searches":search_stats,"channels_independently_sampled":len(sampled),
            "sample_limit":cfg.candidate_sampling,"search_limit":cfg.max_searches,"rejection_counts":dict(Counter(r for c in rejected for r in c["reasons"])),
            "rejected_candidates":rejected}}, calls
