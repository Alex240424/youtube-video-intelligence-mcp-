"""TF-IDF, cosine similarity, and multi-signal scoring pure functions conforming to SPEC-L4-04, SPEC-L4-05, SPEC-L4-06."""

from __future__ import annotations

from collections import Counter
import math
from typing import Any, Dict, List, Sequence, Tuple


def compute_tfidf_vectors(docs: Sequence[Counter[str]]) -> list[dict[str, float]]:
    """Compute L2-normalised smoothed TF-IDF sparse vectors (SPEC-L4-04)."""
    n_docs = len(docs)
    if n_docs == 0:
        return []

    # Document frequency
    df: Counter[str] = Counter()
    for doc in docs:
        for term in doc.keys():
            df[term] += 1

    vectors: list[dict[str, float]] = []
    for doc in docs:
        vec: dict[str, float] = {}
        sq_sum = 0.0
        for term, tf in doc.items():
            if tf <= 0:
                continue
            idf = math.log((1.0 + n_docs) / (1.0 + df[term])) + 1.0
            w = (1.0 + math.log(tf)) * idf
            vec[term] = w
            sq_sum += w * w

        norm = math.sqrt(sq_sum)
        if norm > 0.0:
            for term in vec:
                vec[term] /= norm

        vectors.append(vec)

    return vectors


def cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
    """Compute cosine similarity (dot product of L2-normalised vectors) in [0, 1]."""
    if not a or not b:
        return 0.0

    # Iterate over smaller dict
    if len(a) > len(b):
        a, b = b, a

    dot = 0.0
    for term, val_a in a.items():
        if term in b:
            dot += val_a * b[term]

    return max(0.0, min(1.0, dot))


def score_video_similarity(
    seed_id: str,
    seed_channel_id: str,
    seed_category_id: str | None,
    seed_duration: int | None,
    seed_language: str | None,
    cand_id: str,
    cand_channel_id: str,
    cand_category_id: str | None,
    cand_duration: int | None,
    cand_language: str | None,
    s_text: float,
    shared_terms: list[str],
    weights: dict[str, float],
    duration_cap: float = 1.3862943611198906,
) -> tuple[float, list[dict[str, Any]]]:
    """Calculate multi-signal video similarity score with missing-signal renormalisation (SPEC-L4-05)."""
    active_weights: dict[str, float] = {}
    signal_scores: dict[str, float] = {}
    signal_reasons: dict[str, dict[str, Any]] = {}

    # 1. Text signal
    # Zero overlap is evidence, not a missing signal.
    active_weights["text"] = weights.get("text", 0.60)
    signal_scores["text"] = s_text
    if s_text > 0:
        signal_reasons["text"] = {"signal": "text", "shared_terms": shared_terms[:5]}

    # 2. Category signal
    if seed_category_id is not None and cand_category_id is not None:
        active_weights["category"] = weights.get("category", 0.10)
        is_same = 1.0 if seed_category_id == cand_category_id else 0.0
        signal_scores["category"] = is_same
        if is_same > 0:
            signal_reasons["category"] = {
                "signal": "category",
                "shared_category": seed_category_id,
            }

    # 3. Channel signal
    active_weights["channel"] = weights.get("channel", 0.10)
    is_same_chan = 1.0 if seed_channel_id == cand_channel_id else 0.0
    signal_scores["channel"] = is_same_chan
    if is_same_chan > 0:
        signal_reasons["channel"] = {
            "signal": "channel",
            "same_channel": True,
        }

    # 4. Duration signal
    if seed_duration is not None and cand_duration is not None and seed_duration > 0 and cand_duration > 0:
        active_weights["duration"] = weights.get("duration", 0.10)
        ratio = abs(math.log(cand_duration / seed_duration))
        s_dur = max(0.0, 1.0 - min(ratio, duration_cap) / duration_cap)
        signal_scores["duration"] = s_dur
        if s_dur > 0.0:
            signal_reasons["duration"] = {
                "signal": "duration",
                "duration_closeness": round(s_dur, 2),
            }

    # 5. Language signal
    if seed_language is not None and cand_language is not None:
        active_weights["language"] = weights.get("language", 0.10)
        is_same_lang = 1.0 if seed_language.lower() == cand_language.lower() else 0.0
        signal_scores["language"] = is_same_lang
        if is_same_lang > 0:
            signal_reasons["language"] = {
                "signal": "language",
                "matching_language": seed_language,
            }

    total_weight = sum(active_weights.values())
    if total_weight <= 0.0:
        return 0.0, []

    final_score = 0.0
    reasons: list[dict[str, Any]] = []

    for sig, w in active_weights.items():
        s = signal_scores.get(sig, 0.0)
        norm_w = w / total_weight
        contrib = norm_w * s
        final_score += contrib

        if sig in signal_reasons and contrib > 0.0:
            r = dict(signal_reasons[sig])
            r["contribution"] = round(contrib, 6)
            reasons.append(r)

    # Sort reasons by contribution descending
    reasons.sort(key=lambda x: x.get("contribution", 0.0), reverse=True)
    return round(min(1.0, max(0.0, final_score)), 4), reasons


def score_channel_similarity(
    s_text: float,
    seed_topics: Sequence[str],
    cand_topics: Sequence[str],
    seed_mean_dur: float | None,
    cand_mean_dur: float | None,
    seed_lang: str | None,
    cand_lang: str | None,
    seed_country: str | None,
    cand_country: str | None,
    seed_subs: int | None,
    cand_subs: int | None,
    weights: dict[str, float],
    duration_cap: float = 1.3862943611198906,
) -> tuple[float, list[dict[str, Any]]]:
    """Calculate multi-signal channel similarity score with missing-signal renormalisation (SPEC-L4-06)."""
    active_weights: dict[str, float] = {}
    signal_scores: dict[str, float] = {}
    signal_reasons: dict[str, dict[str, Any]] = {}

    # 1. Text
    active_weights["text"] = weights.get("text", 0.65)
    signal_scores["text"] = s_text
    if s_text > 0:
        signal_reasons["text"] = {"signal": "text"}

    # 2. Topics (Jaccard)
    if seed_topics or cand_topics:
        active_weights["topics"] = weights.get("topics", 0.15)
        st = set(t.lower() for t in seed_topics)
        ct = set(t.lower() for t in cand_topics)
        union = st | ct
        jaccard = len(st & ct) / len(union) if union else 0.0
        signal_scores["topics"] = jaccard
        if jaccard > 0:
            signal_reasons["topics"] = {"signal": "topics", "shared_topics": list(st & ct)[:3]}

    # 3. Duration
    if seed_mean_dur and cand_mean_dur and seed_mean_dur > 0 and cand_mean_dur > 0:
        active_weights["duration"] = weights.get("duration", 0.05)
        ratio = abs(math.log(cand_mean_dur / seed_mean_dur))
        s_dur = max(0.0, 1.0 - min(ratio, duration_cap) / duration_cap)
        signal_scores["duration"] = s_dur
        if s_dur > 0.0:
            signal_reasons["duration"] = {"signal": "duration"}

    # 4. Language
    if seed_lang and cand_lang:
        active_weights["language"] = weights.get("language", 0.05)
        is_same = 1.0 if seed_lang.lower() == cand_lang.lower() else 0.0
        signal_scores["language"] = is_same
        if is_same > 0:
            signal_reasons["language"] = {"signal": "language"}

    # 5. Country
    if seed_country and cand_country:
        active_weights["country"] = weights.get("country", 0.05)
        is_same = 1.0 if seed_country.upper() == cand_country.upper() else 0.0
        signal_scores["country"] = is_same
        if is_same > 0:
            signal_reasons["country"] = {"signal": "country"}

    # 6. Size
    if seed_subs is not None and cand_subs is not None and seed_subs > 0 and cand_subs > 0:
        active_weights["size"] = weights.get("size", 0.05)
        log_diff = abs(math.log10(cand_subs) - math.log10(seed_subs))
        s_size = max(0.0, 1.0 - min(log_diff, 2.0) / 2.0)
        signal_scores["size"] = s_size
        if s_size > 0.0:
            signal_reasons["size"] = {"signal": "size"}

    total_weight = sum(active_weights.values())
    if total_weight <= 0.0:
        return 0.0, []

    final_score = 0.0
    reasons: list[dict[str, Any]] = []

    for sig, w in active_weights.items():
        s = signal_scores.get(sig, 0.0)
        norm_w = w / total_weight
        contrib = norm_w * s
        final_score += contrib

        if sig in signal_reasons and contrib > 0.0:
            r = dict(signal_reasons[sig])
            r["contribution"] = round(contrib, 6)
            reasons.append(r)

    reasons.sort(key=lambda x: x.get("contribution", 0.0), reverse=True)
    return round(min(1.0, max(0.0, final_score)), 4), reasons
