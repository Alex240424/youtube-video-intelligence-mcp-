"""Auditable English subject vocabulary for channel discovery.

Canonical labels are topics, never creator names or candidate IDs. Title
occurrences provide independent evidence; descriptions/tags cannot create a
classified upload. Unknown subject areas retain the lexical discovery path.
"""
from __future__ import annotations

from collections import Counter
import re
from yt_mcp.core.text import topic_tokens

# Each canonical leaf has a broad family and alternative title expressions.
# Keep ambiguous single words (e.g. puzzle, model, network) out of this table.
_SUBJECTS = {
    'mathematics': ('mathematics', 'mathematics|math|maths|mathematical'),
    'linear algebra': ('mathematics', 'linear algebra|eigenvector|eigenvalue|matrix multiplication|matrices|matrix|vector space|linear transformation|determinant|singular value decomposition|dot product|cross product|basis vector'),
    'calculus': ('mathematics', 'calculus|integral|integration|derivative|differentiation|taylor series|fourier transform|fourier series|limits and continuity'),
    'probability': ('mathematics', 'probability|random variable|bayes theorem|bayesian|expected value|law of large numbers|central limit theorem'),
    'statistics': ('mathematics', 'statistics|statistical inference|hypothesis testing|regression analysis|confidence interval|normal distribution'),
    'number theory': ('mathematics', 'number theory|prime number|primes|modular arithmetic|riemann hypothesis|divisibility|diophantine|euclidean algorithm'),
    'geometry': ('mathematics', 'geometry|geometric|trigonometry|pythagorean|fractal|polyhedron|tessellation|non euclidean|unit circle'),
    'combinatorics': ('mathematics', 'combinatorics|permutation|binomial coefficient|graph theory|counting principle'),
    'complex analysis': ('mathematics', 'complex analysis|complex number|imaginary number|complex plane|euler formula|analytic function'),
    'real analysis': ('mathematics', 'real analysis|uniform convergence|infinite series|epsilon delta|uniform continuity|power series'),
    'differential equations': ('mathematics', 'ordinary differential equation|partial differential equation|differential equation|laplace transform|boundary value problem'),
    'information theory': ('mathematics', 'information theory|shannon entropy|information entropy|huffman coding|mutual information'),
    'mathematical puzzles': ('mathematics', 'mathematical puzzle|math puzzle|mathematics puzzle|mathematical problem solving|math problem'),
    'physics': ('physics', 'physics|physical science'),
    'quantum mechanics': ('physics', 'quantum|quantum mechanics|wavefunction|schrodinger|entanglement|quantum computing'),
    'classical mechanics': ('physics', 'classical mechanics|newton law|kinematics|momentum|lagrangian|hamiltonian mechanics'),
    'electromagnetism': ('physics', 'electromagnetism|electric field|magnetic field|maxwell equation|electrostatics'),
    'astronomy': ('physics', 'astronomy|astrophysics|cosmology|black hole|solar system|exoplanet|gravitational wave'),
    'thermodynamics': ('physics', 'thermodynamics|heat engine|statistical mechanics'),
    'machine learning': ('computing', 'machine learning|supervised learning|unsupervised learning|reinforcement learning|random forest|decision tree|gradient descent'),
    'neural networks': ('computing', 'neural network|deep learning|backpropagation|neural net|transformer architecture|llm|large language model|convolutional network|attention mechanism'),
    'programming': ('computing', 'programming|python|javascript|typescript|cpp|csharp|java programming|rust programming|software development|coding'),
    'algorithms': ('computing', 'algorithm|data structure|dynamic programming|binary search|sorting algorithm|linked list|graph traversal'),
    'web development': ('computing', 'web development|frontend|backend|html|css|react js|node js|rest api'),
    'computer systems': ('computing', 'operating system|computer architecture|distributed system|computer network|linux|database|sql|cloud computing'),
    'cybersecurity': ('computing', 'cybersecurity|network security|cryptography|penetration testing|malware analysis'),
    'chemistry': ('chemistry', 'chemistry|chemical reaction|periodic table|organic chemistry|stoichiometry|molecular structure'),
    'biology': ('biology', 'biology|genetics|cell biology|dna|rna|evolution|photosynthesis|microbiology|immunology'),
    'anatomy': ('biology', 'anatomy|physiology|nervous system|cardiovascular system|musculoskeletal'),
    'history': ('humanities', 'history|historical|ancient civilization|medieval|world war|roman empire|industrial revolution|archaeology'),
    'philosophy': ('humanities', 'philosophy|epistemology|metaphysics|stoicism|ethics|existentialism'),
    'economics': ('finance', 'economics|macroeconomics|microeconomics|inflation|monetary policy|supply and demand|gross domestic product'),
    'investing': ('finance', 'investing|stock market|index fund|portfolio diversification|compound interest|asset allocation|financial statement'),
    'baking': ('food', 'baking|sourdough|bread baking|pastry|cake recipe|bread recipe|croissant'),
    'cooking': ('food', 'cooking|recipe|culinary|pasta|curry|stir fry|meal prep'),
    'photography': ('arts', 'photography|camera lens|shutter speed|aperture|portrait lighting|photo editing'),
    'painting': ('arts', 'painting|watercolor|watercolour|oil painting|acrylic painting|color theory|drawing technique'),
    'music theory': ('music', 'music theory|chord progression|musical scale|harmony|counterpoint|sight reading'),
    'guitar': ('music', 'guitar|guitar chord|fingerstyle|guitar solo'),
    'piano': ('music', 'piano|piano chord|piano technique|piano improvisation'),
    'gardening': ('gardening', 'gardening|vegetable garden|composting|plant propagation|raised bed|hydroponics'),
    'fitness': ('fitness', 'strength training|weight training|bodybuilding|workout|resistance training|cardio|calisthenics'),
    'chess': ('games', 'chess|chess opening|endgame|checkmate|sicilian defense'),
}

# Broad labels are useful context, but not a substitute for a technical leaf.
BROAD = frozenset({'mathematics', 'physics', 'programming'})
FAMILY = {key: spec[0] for key, spec in _SUBJECTS.items()}
_ALIASES = {key: tuple(tuple(topic_tokens(a)) for a in spec[1].split('|')) for key,spec in _SUBJECTS.items()}


def classify_title(text: str) -> set[str]:
    """Match normalized contiguous expressions; no fuzzy substring matches."""
    words = tuple(topic_tokens(text))
    return {key for key, aliases in _ALIASES.items() if any(
        alias and any(words[i:i+len(alias)] == alias for i in range(len(words)-len(alias)+1))
        for alias in aliases)}


def subject_counts(titles) -> Counter:
    return Counter(t for title in titles for t in sorted(classify_title(title)))


def supported_subjects(titles) -> Counter:
    titles = list(titles)
    counts = subject_counts(titles)
    # Activate only when enough distinct uploads give independent evidence.
    classified = sum(bool(classify_title(title)) for title in titles)
    if classified < min(2, len(titles)) or classified < .2 * len(titles):
        return Counter()
    return counts


def subject_queries(counts: Counter, limit: int) -> list[str]:
    """Specific topics first, favor distinct families, then breadth within each."""
    # Single incidental mentions cannot monopolize query slots when enough
    # recurring subjects exist. Within supported subjects, prefer technical
    # leaves and prioritize a family's overall title evidence.
    recurring = {t for t,n in counts.items() if n >= 2}
    remaining = set(counts)
    family_mass = Counter()
    for key,n in counts.items():
        family_mass[FAMILY[key]] += min(n, 8)
    used_families = set()
    out = []
    while remaining and len(out) < limit:
        leaf = max(remaining, key=lambda t: (t not in BROAD, t in recurring,
                                              min(counts[t], 8) + min(family_mass[FAMILY[t]], 12)/4
                                              + (1 if FAMILY[t] not in used_families else 0),
                                              len(t.split()), t))
        remaining.remove(leaf)
        out.append(leaf)
        used_families.add(FAMILY[leaf])
    return out


def topic_match(title: str, seed: Counter) -> tuple[float, set[str]]:
    """Exact leaf or related specialist in a well-established broad family."""
    cand = classify_title(title)
    exact = cand & seed.keys()
    if exact - BROAD:
        return 1.0, exact
    # Broad-only title matches are weaker; avoid using generic domain labels
    # as a bridge from one niche to any unrelated subject in that family.
    if exact:
        return .55, exact
    broad_families = {family for family in set(FAMILY.values()) if
        sum(1 for key in seed if FAMILY[key] == family and key not in BROAD) >= 2
        or any(key in BROAD and FAMILY[key] == family and seed[key] >= 2 for key in seed)}
    related = {t for t in cand - BROAD if FAMILY[t] in broad_families}
    return (.55, related) if related else (0.0, set())
