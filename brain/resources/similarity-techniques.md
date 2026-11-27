---
title: similarity-techniques
tags: [historical]
record_status: historical-metadata-incomplete
---
# Similarity Techniques: Metadata-Driven Vector Scoring

> **Current-version clarification (2026-11-27):** For current FR-2 subject-aware ranking and limitations see [[channel-subject-discovery]]; FR-1 and FR-3 current weights are in [[canonical-video-relevance]].

**Requirement Trace:** FR-1, FR-2, FR-3, FR-5, CON-2  
**Related Notes:** [[provider-interface]], [[playlist-constraint-satisfaction]]

## Context & Constraint
The YouTube Data API v3 does not expose watch history, related videos (`relatedToVideoId` was deprecated), or related channels endpoints (`CON-2`). Therefore, the system must independently compute similarity between items using objective video and channel metadata.

## Canonical v1.2 policy
Video titles and tags anchor relevance; descriptions corroborate rather than dominate and promotional lines are removed. Channels are discovered using subject queries over video content and ranked with sampled upload profiles, excluding brand-name terms. The canonical video weights are text 0.75, category 0.075, channel 0.025, duration 0.075, language 0.075. The historical equations and defaults below are design background; see `src/yt_mcp` and `config.toml` for executable rules. Lexical matching is not semantic understanding.

## Mathematical Formulation

### 1. TF-IDF Text Vectorization
Given a document collection $D = \{d_1, \dots, d_N\}$ comprising concatenated text fields (`title`, `description`, `tags`):
- Term Frequency: $\text{TF}(t, d) = \frac{f_{t,d}}{\sum_{t' \in d} f_{t',d}}$
- Inverse Document Frequency: $\text{IDF}(t, D) = \log\left(\frac{1 + |D|}{1 + |\{d \in D : t \in d\}|}\right) + 1$
- Text Vector: $\mathbf{v}_d = [\text{TF-IDF}(t_1, d), \dots, \text{TF-IDF}(t_V, d)]$

### 2. Cosine Similarity
Between seed vector $\mathbf{u}$ and candidate vector $\mathbf{v}$:
$$\text{Sim}_{\text{text}}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2}$$

### 3. Multi-Signal Composite Scoring
To account for non-textual structural affinity, we incorporate weighted domain signals:
$$\text{Score}(u, v) = w_{\text{text}} \cdot \text{Sim}_{\text{text}} + w_{\text{cat}} \cdot \mathbb{I}(\text{cat}_u = \text{cat}_v) + w_{\text{chan}} \cdot \mathbb{I}(\text{chan}_u = \text{chan}_v) + w_{\text{dur}} \cdot \text{Prox}_{\text{dur}}(u, v) + w_{\text{lang}} \cdot \mathbb{I}(\text{lang}_u = \text{lang}_v)$$

Where:
- $\text{Prox}_{\text{dur}}(u, v) = \exp\left(-\frac{|\text{dur}_u - \text{dur}_v|}{\max(\text{dur}_u, \text{dur}_v, 1)}\right)$
- Default weights: $w_{\text{text}} = 0.55, w_{\text{cat}} = 0.15, w_{\text{chan}} = 0.15, w_{\text{dur}} = 0.10, w_{\text{lang}} = 0.05$.
- Normalized sum of weights equals 1.0.

## Implementation Guidelines
- Pre-processing: lowercase, regex tokenization, punctuation removal, stop-word filtering.
- Fallback: when `tags` are empty or absent, concatenate `title` and `description` without error.
- Transparency: every returned score must include human-readable `reasons` explaining component contributions.

- Current related note: [[channel-subject-discovery]].

- Current related note: [[canonical-video-relevance]].
