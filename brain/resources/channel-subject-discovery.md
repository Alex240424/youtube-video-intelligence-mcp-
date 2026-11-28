---
title: channel-subject-discovery
date: 2026-11-27
authors: [ChatGPT]
tags: [technical-research, channels, similarity, FR-2]
record_status: design-requirements-documented-implementation-unverified
---

# Channel subject discovery and similarity ranking

**Requirement trace:** FR-2, FR-2.1–FR-2.5, NFR-ACC-1

**Primary source:** `docs/Software_Requirements_Specification.pdf`, section 3.2, page 7.

**Related notes:** [[similarity-techniques]], [[provider-interface]], [[canonical-video-relevance]]

## 1. Purpose

FR-2 requires the system to accept a YouTube channel URL, handle or channel ID and return a ranked list of similar channels.

The purpose is to discover channels with related subject matter using available channel and video metadata.

## 2. Requirements from the SRS

### FR-2.1 — Channel identification

The system shall accept a channel URL, an @handle or a channel ID and resolve it to a channel ID.

### FR-2.2 — Channel profile construction

The system shall build a channel profile from channel metadata and, where needed, titles and tags from a sample of the channel's uploads.

This allows channels with sparse descriptions to have usable profile features.

### FR-2.3 — Candidate channel discovery

The system shall generate candidate channels from metadata-based sources.

Examples specified by the SRS include:
- Topic keyword search.
- Channels belonging to videos similar to the sampled uploads.

These are examples of permitted discovery approaches, not evidence of an implemented algorithm.

### FR-2.4 — Candidate ranking

The system shall rank candidate channels using:
- TF-IDF cosine similarity.
- Additional weighted signals.

Results shall be returned in descending order, excluding the seed channel. Each result shall contain:
- Channel ID.
- Channel title.
- Similarity score.
- Reasons explaining the score.

### FR-2.5 — Error handling

The system shall return a clear error when:
- The supplied handle or ID does not exist.
- The channel has no usable data.

## 3. Constraints

The product scope specifies:
- Official YouTube Data API v3 only.
- No scraping or unofficial APIs.
- No dependency on watch history.

All YouTube access must go through the provider interface.

## 4. Design notes from existing research

The related `similarity-techniques.md` note describes subject-oriented queries and sampled upload profiles as part of the documented design direction.

It also describes excluding brand-name terms during channel discovery.

These details are design claims from existing research. They are not independently established by the FR-2 wording in the SRS and have not been verified against executable source code.

## 5. Ranking evaluation

NFR-ACC-1 requires the similarity-ranking mechanism for FR-1 and FR-2 to be evaluated against a documented dataset of manually assessed similar and dissimilar video or channel pairs.

Ranking-quality measurements and evaluation evidence should be recorded separately from implementation claims.

## 6. Verification status

**SRS requirements:** Documented from the original team SRS.

**Design approach:** Partially documented in related research notes.

**Executable implementation:** Not verified. The current repository source directory contains only `.gitkeep`.

**Tests:** Not verified.

**Team review:** Pending.

Do not describe FR-2 as implemented or tested until source code and test evidence are available.

## 7. Open verification tasks

- Verify channel URL, handle and ID resolution.
- Verify channel profile construction and upload sampling.
- Verify candidate discovery sources.
- Verify TF-IDF and weighted ranking behaviour.
- Verify exclusion of the seed channel and explanation fields.
- Verify invalid-channel and unusable-data errors.
- Verify ranking evaluation against manually assessed channel pairs.

## 8. Reference v1.3.1 subject-aware discovery

The following details come from the existing AI-assisted
reference implementation research associated with Task 1c,
Issue #11 and PR #13. They are reference-level findings,
not proof that the implementation has been integrated into
the current team repository.

### Reference algorithm parameters

- Fetch up to 150 seed channel uploads.
- Sample up to 45 seed uploads.
- Evaluate up to 20 candidate channels.
- Sample up to 15 videos per candidate from a window of 50.
- Use title-supported subjects and brand filtering.
- Use independent upload evidence for candidate ranking.
- When classified subjects exist, combine 65% lexical
  similarity and 35% subject similarity.
- Otherwise, use lexical evidence.
- Allow up to four discovery searches.

### Historical evaluation evidence

Two user-supplied live public-metadata reports from server
v1.3.0 were evaluated using historical AI-assisted topical
relevance judgments.

| Seed | Channel ID | Original run record |
|---|---|---|
| 3Blue1Brown | `UCYO_jab_esuFRV4b17AJtAw` | `fr2_v13_report.json` |
| freeCodeCamp.org | `UC8butISFwT-Wl7EV0hUK0BQ` | `fr2_programming_report.json` |

#### Run 1: 3Blue1Brown

| Rank | Returned channel | Score | Historical relevance label |
|---|---|---:|---|
| 1 | 41 days | 0.3097 | Relevant |
| 2 | rx_math | 0.2749 | Relevant |
| 3 | The Math Sorcerer | 0.2637 | Relevant |
| 4 | ThatMathThing | 0.2446 | Relevant |
| 5 | freeCodeCamp.org | 0.2416 | Not relevant (partial topical overlap) |

Returned precision: 4/5 = 80%.
Precision@5: 4/5 = 80%.

#### Run 2: freeCodeCamp.org

| Rank | Returned channel | Score | Historical relevance label |
|---|---|---:|---|
| 1 | Code With Sundram | 0.4654 | Relevant |
| 2 | Programming with Mosh | 0.3634 | Relevant |
| 3 | SuperSimpleDev | 0.3629 | Relevant |
| 4 | Learn with Maktum | 0.2806 | Relevant |

Returned precision: 4/4 = 100%.
Precision@5: 4/5 = 80%.

One of the five evaluation slots was unfilled.

#### Evaluation reproducibility

The v1.3.1 reference kit contains the historical labels,
returned channel identifiers, scores, relevance rationales
and representative upload examples in:

- `evaluation/historical_live_ranking_labels.json`
- `evaluation/ranking_results.json`
- `docs/phase6_evaluation_report.md`

The offline evaluator is `scripts/phase6_ranking.py`.

Returned precision is relevant results divided by returned
results. Precision@5 is relevant results divided by five,
with unfilled slots counted as zero.

The historical metrics can be recomputed from the preserved
labels without making live YouTube requests. Repeating live
discovery may produce different results because public
metadata, upload windows and search results can change.

The original reports are retained locally. The listed
reference evidence files are not yet integrated into the
team repository and are intended for later evaluation work.

These are historical, AI-assisted relevance judgments,
not independently validated human gold labels.
Misclassification, generic topic labels, sampling bias and
limited seed coverage remain limitations. No general accuracy
or recall claim is made.

#### TR-7 traceability

TR-7 requires a ranking-evaluation test that computes the
chosen metric specified by NFR-ACC-2 on the evaluation dataset.

The corresponding reference entries are:

- `docs/traceability.md`: TR-7 (SRS page 14).
- `docs/traceability.csv`: requirement ID TR-7.
- `tests/test_phase6_evaluation.py`.
- `scripts/phase6_ranking.py`.

See also [[reliability-and-evaluation-gates]].

Independent label review and verification against the
integrated implementation remain pending.

### Reference sources

- `src/yt_mcp/services/similar_channels.py`
- `src/yt_mcp/core/channel_subjects.py`
- `config.toml` (channels section)
- `docs/v1_3_release_report.md`

**Additional reference trace:** FR-2, NFR-ACC, TR-7.

**Verification status:** Confirm these parameters against
the reference source during review and against the integrated
implementation and tests during Stages 3 and 4.

**Related knowledge:** [[index]] [[similarity-techniques]]

**Independent team review:** Pending.
