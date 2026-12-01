# v1.2.1 release candidate — FR-2 targeted repair

Date: 26 November 2026. Baseline: v1.2.0 release archive; canonical runtime `src/yt_mcp`.

## Observed failure and design

The user's v1.2 live 3Blue1Brown test searched `information` and `information theory`, discovered 36 candidates and qualified none. This is a candidate-discovery and profile-coverage failure for the tested channel, not proof that no related channels exist. v1.2's two searches and 15-upload seed sample are replaced by the following bounded workflow:

| Step | Default v1.2.1 behavior |
|---|---|
| Seed | Fetch at most 150 upload entries, sample up to 45 evenly spaced positions within the returned window, then get real video metadata. This is not lifetime sampling. |
| Subject discovery | Use normalized titles, tags, description and topic labels; prefer distinct coherent phrases, avoid unsupported channel-brand words and weak single-word queries. |
| Search | Two initial logical video searches (up to 25 videos each), then up to two distinct fallback searches if the number of qualified channels is below the request. |
| Candidate selection | Round-robin per-query preliminary relevance groups; at most 20 independent candidate profiles; each fetches up to 50 upload entries and samples up to 15 video records across that window. |
| Evidence | Search-hit evidence alone does not qualify a channel. Require independently sampled uploads, configured minimum overlap (0.25) and text score (0.12), and supporting shared terms/multiple uploads. Reject weak generic single-word matches and unrelated titles with boilerplate tags. |
| Ranking | Blend whole-profile TF-IDF cosine (60%) and the maximum of whole-profile / best seed subject cluster cosine (40%); feed the result into the existing weighted text, topics, duration, language, country and size score. Weights and thresholds remain configurable. |
| Diagnostics | Seed fetch/sample size, search queries, search-hit filtering, fallback usage, independent sampling limits, per-candidate rejection reason codes and upload evidence. `independent_sample_budget` means unassessed, not irrelevant. |

Candidate discovery is still lexical, English-oriented and dependent on available metadata. The upload window may exclude older content; no guarantee of five results or semantic equivalence. No specific live channel names are hard-coded in the ranking. Independent sample cap limits the maximum default returned count to 20 even when 25 are requested. Search queries and candidate titles originate from untrusted metadata, not instructions. No new write capability or approval bypass was introduced.

## Quota and compatibility

The registry reserves `max_searches * search_cost + (12 + 3*max_searches + 11*candidate_sampling) * list_cost`, multiplied by configured GET retry attempts for the live provider. This upper bound covers the initial resolution, bounded seed and candidate playlist paging, metadata batches and both discovery rounds. Default reservation is 1,932 local weighted credits (644 before retry multiplication); unused reservation is released after completion, actual HTTP attempts are durably charged. A normal no-retry run often uses much less. The local weighted budget is not Google's actual billing. If the full reservation cannot fit, the workflow fails before any provider call. The local OAuth token store, persistent quota database, proposal database and receipt namespaces are unchanged. Keep credentials/state outside the archive. No new dependency.

## Verification and limits

Ten synthetic/mocked regression tests added: evenly spaced samples, recent-series bias, fallback success and early stop, honest empty results, independent-upload requirement, pre-network quota rejection, descriptive candidate names/tag noise, candidate sampling cap, and paginated mock-HTTP integration with durable quota charges. The previous 148 cases are retained; one former assertion limiting FR-2 to two queries was updated to check the configured maximum of four. The query-sensitive multi-topic fixture returns four relevant specialist channels rather than only the dominant topic and rejects an incidental-match channel. This fixture is not a real-world accuracy benchmark.

Local execution: Linux, Python 3.13.5, 158 tests passed; five local-check steps, canonical offline demo, Second Brain (28 notes / 0 broken links), Agent Skills (5 files), and secret scan (0 violations) passed. No live Google credentials or real API calls were used here. User-reported v1.2 live FR-1 and FR-5 results and automatic token refresh are prior-version observations. The subscription analysis response was interrupted by the Claude message limit; the token timestamps did advance. The v1.2.1 real ranking outcome, Windows test run, final GitHub CI, full SRS audit, skills demonstrations, and empirical performance evaluation are still acceptance tasks. See `EXECUTION_GUIDE.md` section 7 for a direct read-only stdio test without Claude. The original four PDFs and historical release reports are unchanged.
