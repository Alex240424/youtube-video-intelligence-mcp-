"""Text feature extraction and query builder conforming to SPEC-L4-03."""

from __future__ import annotations

from collections import Counter
import re
import unicodedata
from typing import Sequence

# Standard English stop words
ENGLISH_STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does",
    "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from", "further",
    "had", "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll",
    "he's", "her", "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's",
    "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its",
    "itself", "let's", "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of",
    "off", "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over",
    "own", "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some",
    "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then",
    "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this",
    "those", "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "we'd",
    "we'll", "we're", "we've", "were", "weren't", "what", "what's", "when", "when's", "where",
    "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would",
    "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours", "yourself",
    "yourselves", "video", "youtube", "watch", "subscribe", "channel", "chapter", "patreon", "twitter", "facebook", "instagram", "https", "www", "com"
}

URL_REGEX = re.compile(r"https?://\S+|www\.\S+")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
WORD_SPLIT_REGEX = re.compile(r"[^\w]+")


def tokenize(text: str, filter_stop_words: bool = True) -> list[str]:
    """Tokenize raw text conforming to SPEC-L4-03."""
    if not text:
        return []

    # NFKC normalisation & lowercase
    norm = unicodedata.normalize("NFKC", str(text)).lower()

    # Strip URLs and email addresses
    norm = URL_REGEX.sub(" ", norm)
    norm = EMAIL_REGEX.sub(" ", norm)

    # Split on non-letter non-digit characters
    raw_tokens = WORD_SPLIT_REGEX.split(norm)

    tokens: list[str] = []
    for tok in raw_tokens:
        tok = tok.strip()
        # Drop tokens shorter than 2 chars or purely numeric
        if len(tok) < 2 or tok.isdigit():
            continue
        if filter_stop_words and tok in ENGLISH_STOP_WORDS:
            continue
        tokens.append(tok)

    return tokens


# Generic presentation words are not evidence of subject overlap. Keep this
# separate from tokenize() so identifiers and existing metadata APIs stay stable.
TOPIC_NOISE = frozenset("""book books highly recommend recommended amplify partners
partner additional funding fund funded support sponsor sponsored sponsorship
thanks thank help donation donate membership merch links link click follow
social media website official creator creators guest guests episode part
written interactive form example examples simple simply explained explanation
explains explain introduction intro beginner beginners tutorial tutorials course
courses learn learning roadmap guide complete ultimate best new latest today
really actually work works make making made get got want know use used using
one two three four five first second third time minute minutes hour hours
series content education educational knowledge topics topic videos animation
animations amazing awesome please check free join discord newsletter code
underlying understanding comprehensive detailed step steps starting start
genius waste wasting starting entertainment copyright rights reserved business
name called great interesting thing things stuff also really still full
contact personal channelname algorithmically basic basics
""".split()) - {"learning", "code"}

# Strip entire promotional sentences/lines rather than merely removing URLs.
_PROMO = re.compile(r"\b(?:sponsor(?:ed|ship|s)?|patreon|donat(?:e|ion)|affiliate|funding|fund future|support (?:me|us|the channel|this channel)|subscribe|follow (?:me|us)|merch|newsletter|all rights reserved|highly recommend|book recommendation)\b", re.I)


def topic_tokens(text: str) -> list[str]:
    """Conservative English lexical normalization; not a language classifier."""
    out = []
    text = re.sub(r"(?i)\bc\+\+", "cpp", str(text))
    text = re.sub(r"(?i)\bc#", "csharp", text)
    for t in tokenize(text):
        if t in TOPIC_NOISE:
            continue
        # Handle common plural variants without conflating e.g. physics and physic.
        if len(t) > 4 and t.endswith('ies'):
            t = t[:-3] + 'y'
        elif len(t) > 3 and t.endswith('s') and not t.endswith(('ss','ics','us','is','ous')):
            t = t[:-1]
        if t not in TOPIC_NOISE:
            out.append(t)
    return out


def clean_description(description: str) -> str:
    segments = re.split(r"[\r\n]+|(?<=[.!?])\s+", str(description)[:2000])
    return " ".join(s for s in segments if not _PROMO.search(s))[:1000]


def video_anchors(title: str, tags: Sequence[str], description: str = "") -> set[str]:
    anchors = set(topic_tokens(title)) | {t for tag in tags for t in topic_tokens(tag)}
    # Sparse metadata fallback, never allow description-only overlap when
    # ordinary title/tag evidence exists.
    return anchors or set(topic_tokens(clean_description(description)))


def build_video_document(title: str, tags: Sequence[str], description: str) -> Counter[str]:
    """Title/tag-focused document. Limit description to corroborating terms."""
    doc = Counter({t: 8 for t in topic_tokens(title)})
    for tag in tags:
        for t in set(topic_tokens(tag)):
            doc[t] = max(doc[t], 4)
    # Descriptions can reinforce anchors but cannot invent topical overlap.
    desc = set(topic_tokens(clean_description(description)))
    if not doc:
        return Counter({t: 1 for t in desc})
    for t in desc:
        # Keep useful descriptions as a weak signal; the independent anchor
        # gate in discovery prevents generic descriptions qualifying alone.
        if t in doc:
            doc[t] += 1
    return doc


def channel_brand_terms(title: str) -> set[str]:
    # Split CamelCase and digits as well as whitespace (brand names in
    # descriptions are often written differently from the channel title).
    split = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=\d)(?=[A-Za-z])|(?<=[A-Za-z])(?=\d)", " ", str(title))
    return set(topic_tokens(title)) | set(topic_tokens(split))


def build_channel_document(
    title: str,
    topics: Sequence[str],
    description: str,
    upload_titles: Sequence[str] = (),
    upload_tags: Sequence[str] = (),
) -> Counter[str]:
    """Profile content, not channel branding. Sample frequency is bounded."""
    brand = channel_brand_terms(title)
    doc = Counter()
    for t in set(topic_tokens(clean_description(description))) - brand:
        doc[t] += 1
    for topic in topics:
        for t in set(topic_tokens(topic)):
            doc[t] += 3
    for upload in upload_titles:
        for t in set(topic_tokens(upload)) - brand:
            doc[t] += 4
    for tag in upload_tags:
        for t in set(topic_tokens(tag)):
            doc[t] += 2
    return Counter({t: min(w, 24) for t, w in doc.items()})


def title_topic_overlap(topic: str, title: str, tags: Sequence[str] = ()) -> float:
    """Coverage of requested subject terms by title/tags (no promotional text)."""
    subject = set(topic_tokens(topic))
    return len(subject & video_anchors(title, tags)) / len(subject) if subject else 0.0


def learning_roadmap(title: str) -> bool:
    title = str(title).replace("’", "'")
    return bool(re.search(r"\b(?:roadmap|how (?:i(?:'d| would)?|to) (?:learn|study)|(?:learn|study).{0,50}(?:genius|in \d+ days|starting over|waste time)|career path)\b", title, re.I))


def build_queries(title: str, tags: Sequence[str], max_queries: int = 2) -> list[str]:
    """Compact, subject-focused, deduplicated queries from title phrases/tags."""
    # A separator often splits a subject from a series or subtitle. Do not
    # concatenate every word from a long title into a single narrow search.
    phrases = [list(dict.fromkeys(topic_tokens(part))) for part in re.split(r"[|:?!]+", str(title))]
    tag_phrases = [list(dict.fromkeys(topic_tokens(tag))) for tag in tags]
    phrases = [p for p in phrases if p] or [p for p in tag_phrases if p]
    if not phrases:
        return []
    primary = phrases[0][:3]
    candidates = [primary]
    # A distinct title segment can provide a complementary search (e.g.,
    # a series name). Prefer two meaningful terms over one generic word.
    candidates.extend(p[:3] for p in phrases[1:] if len(p) >= 2)
    candidates.extend(p[:3] for p in tag_phrases if len(p) >= 2)
    if len(primary) > 2:
        candidates.append(primary[:2])
    flat = list(dict.fromkeys(t for p in [*phrases, *tag_phrases] for t in p))
    if len(flat) > 1:
        candidates.append(flat[:2])
    queries = list(dict.fromkeys(" ".join(p)[:100].strip() for p in candidates if p))
    return queries[:max_queries]
