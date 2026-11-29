"""Similarity Engine implementing TF-IDF vectorization, cosine similarity, and multi-signal ranking (Task T-12, FR-1.4..1.7, FR-2.4)."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, Field

from youtube_mcp.models import (
    Channel,
    ChannelSimilarityResult,
    SimilarityResult,
    Video,
)

# Common English stop words
STOP_WORDS: Set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but",
    "by", "could", "did", "do", "does", "doing", "down", "during", "each", "few", "for", "from",
    "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him",
    "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me",
    "more", "most", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or",
    "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "she", "should",
    "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "themselves", "then",
    "there", "these", "they", "this", "those", "through", "to", "too", "under", "until", "up",
    "very", "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom", "why",
    "with", "would", "you", "your", "yours", "yourself", "yourselves", "video", "youtube", "channel",
}

TOKEN_REGEX = re.compile(r"[a-zA-Z0-9]{2,}")


class SimilarityWeights(BaseModel):
    """Configurable weights for multi-signal similarity calculation (FR-1.5)."""
    text_weight: float = 0.55
    category_weight: float = 0.15
    channel_weight: float = 0.15
    duration_weight: float = 0.10
    language_weight: float = 0.05


def tokenize(text: str) -> List[str]:
    """Tokenize and remove stop words from text."""
    if not text:
        return []
    tokens = TOKEN_REGEX.findall(text.lower())
    return [t for t in tokens if t not in STOP_WORDS]


def compute_tfidf_vectors(documents: List[str]) -> List[Dict[str, float]]:
    """Compute normalized TF-IDF sparse vectors for a list of document strings."""
    if not documents:
        return []

    doc_tokens = [tokenize(doc) for doc in documents]
    n_docs = len(documents)

    # Document Frequency
    df: Dict[str, int] = Counter()
    for tokens in doc_tokens:
        unique_tokens = set(tokens)
        for t in unique_tokens:
            df[t] += 1

    # Compute TF-IDF
    vectors: List[Dict[str, float]] = []
    for tokens in doc_tokens:
        if not tokens:
            vectors.append({})
            continue

        tf = Counter(tokens)
        doc_len = len(tokens)
        vec: Dict[str, float] = {}
        norm_sq = 0.0

        for t, count in tf.items():
            # Smooth IDF formula: log((1 + N) / (1 + df)) + 1
            idf = math.log((1.0 + n_docs) / (1.0 + df.get(t, 0))) + 1.0
            val = (count / doc_len) * idf
            vec[t] = val
            norm_sq += val * val

        # L2 Normalize vector
        norm = math.sqrt(norm_sq)
        if norm > 0.0:
            for t in vec:
                vec[t] /= norm

        vectors.append(vec)

    return vectors


def cosine_similarity_vectors(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """Compute cosine similarity between two L2-normalized sparse vectors."""
    if not vec_a or not vec_b:
        return 0.0

    # Iterate over the smaller vector
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a

    dot = 0.0
    for term, val_a in vec_a.items():
        if term in vec_b:
            dot += val_a * vec_b[term]

    return min(1.0, max(0.0, dot))


def compute_tfidf_cosine_similarity(text_a: str, text_b: str) -> float:
    """Convenience helper to compute TF-IDF cosine similarity between two texts."""
    vectors = compute_tfidf_vectors([text_a, text_b])
    return cosine_similarity_vectors(vectors[0], vectors[1])


def _video_to_text(video: Video) -> str:
    """Concatenate video metadata into a searchable text corpus."""
    parts = [video.title, video.description]
    if video.tags:
        parts.extend(video.tags)
    return " ".join(parts)


def rank_similar_videos(
    seed: Video,
    candidates: List[Video],
    weights: Optional[SimilarityWeights] = None,
) -> List[SimilarityResult]:
    """Rank candidate videos relative to a seed video using TF-IDF and weighted signals (FR-1.4..1.7)."""
    if weights is None:
        weights = SimilarityWeights()

    # Exclude seed video itself (FR-1.6)
    filtered_candidates = [c for c in candidates if c.video_id != seed.video_id]
    if not filtered_candidates:
        return []

    # Build corpus for TF-IDF: seed is index 0, candidates are 1..N
    seed_text = _video_to_text(seed)
    cand_texts = [_video_to_text(c) for c in filtered_candidates]
    all_texts = [seed_text] + cand_texts

    vectors = compute_tfidf_vectors(all_texts)
    seed_vec = vectors[0]

    results: List[SimilarityResult] = []

    for i, candidate in enumerate(filtered_candidates):
        cand_vec = vectors[i + 1]
        text_sim = cosine_similarity_vectors(seed_vec, cand_vec)

        reasons: List[str] = []
        if text_sim > 0.0:
            reasons.append(f"text similarity ({text_sim:.2f})")

        # Category match
        cat_match = 1.0 if (seed.category_id and seed.category_id == candidate.category_id) else 0.0
        if cat_match:
            reasons.append(f"same category: {candidate.category_name or candidate.category_id}")

        # Channel match
        chan_match = 1.0 if (seed.channel_id and seed.channel_id == candidate.channel_id) else 0.0
        if chan_match:
            reasons.append(f"same channel: {candidate.channel_title}")

        # Duration closeness: exp(-|dur_a - dur_b| / max(dur_a, dur_b))
        dur_closeness = 0.0
        if seed.duration_seconds and candidate.duration_seconds:
            diff = abs(seed.duration_seconds - candidate.duration_seconds)
            max_dur = max(seed.duration_seconds, candidate.duration_seconds, 1)
            dur_closeness = math.exp(-float(diff) / float(max_dur))
            if dur_closeness > 0.6:
                reasons.append(f"duration proximity ({int(dur_closeness * 100)}%)")

        # Language match (both match if identical or both unspecified)
        lang_match = 1.0 if (
            (seed.language and candidate.language and seed.language.lower() == candidate.language.lower())
            or (seed.language is None and candidate.language is None)
        ) else 0.0
        if lang_match and seed.language:
            reasons.append(f"matching language: {candidate.language}")

        # Composite score
        total_score = (
            text_sim * weights.text_weight
            + cat_match * weights.category_weight
            + chan_match * weights.channel_weight
            + dur_closeness * weights.duration_weight
            + lang_match * weights.language_weight
        )

        results.append(
            SimilarityResult(
                video_id=candidate.video_id,
                title=candidate.title,
                channel=candidate.channel_title,
                duration_seconds=candidate.duration_seconds,
                score=round(total_score, 4),
                reasons=reasons or ["topical relevance"],
            )
        )

    # Sort descending by score, deterministic tie-breaking by video_id
    results.sort(key=lambda r: (-r.score, r.video_id))
    return results


def _channel_to_text(channel: Channel) -> str:
    parts = [channel.title, channel.description]
    if channel.topic_keywords:
        parts.extend(channel.topic_keywords)
    return " ".join(parts)


def rank_similar_channels(
    seed: Channel,
    candidates: List[Channel],
    candidate_samples: Optional[Dict[str, List[Video]]] = None,
) -> List[ChannelSimilarityResult]:
    """Rank candidate channels relative to a seed channel (FR-2.4)."""
    filtered = [c for c in candidates if c.channel_id != seed.channel_id]
    if not filtered:
        return []

    # Enrich channel texts with sample upload titles/tags if present
    def build_enriched_text(ch: Channel) -> str:
        base = _channel_to_text(ch)
        if candidate_samples and ch.channel_id in candidate_samples:
            sample_videos = candidate_samples[ch.channel_id]
            sample_text = " ".join(_video_to_text(v) for v in sample_videos)
            return f"{base} {sample_text}"
        return base

    seed_text = build_enriched_text(seed)
    all_texts = [seed_text] + [build_enriched_text(c) for c in filtered]
    vectors = compute_tfidf_vectors(all_texts)
    seed_vec = vectors[0]

    results: List[ChannelSimilarityResult] = []
    for i, candidate in enumerate(filtered):
        cand_vec = vectors[i + 1]
        text_sim = cosine_similarity_vectors(seed_vec, cand_vec)

        reasons: List[str] = []
        if text_sim > 0.0:
            reasons.append(f"topic & content overlap ({text_sim:.2f})")

        # Topic keyword intersection
        if seed.topic_keywords and candidate.topic_keywords:
            overlap = set(seed.topic_keywords).intersection(set(candidate.topic_keywords))
            if overlap:
                reasons.append(f"shared topics: {', '.join(sorted(list(overlap))[:3])}")

        score = round(text_sim, 4)
        results.append(
            ChannelSimilarityResult(
                channel_id=candidate.channel_id,
                title=candidate.title,
                handle=candidate.handle,
                score=score,
                reasons=reasons or ["thematic similarity"],
            )
        )

    results.sort(key=lambda r: (-r.score, r.channel_id))
    return results
