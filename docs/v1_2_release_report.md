# v1.2 release candidate — repair and verification report

Date: 26 November 2026. Baseline: supplied v1.1.0 archive. Canonical runtime: `src/yt_mcp`. Original four PDFs retained unchanged. This is a release candidate pending acceptance on Windows with the user's actual API and Claude Desktop.

## Defects and changes

| Area | Observed v1.1 issue | v1.2 change / offline evidence |
|---|---|---|
| FR-1 | Neural-network search matched unrelated videos via creator and sponsorship text | Title/tag anchors, cleaned corroborating descriptions, compact subject queries, meaningful overlap and cosine gate, lower structural weights; adversarial synthetic ranking cases |
| FR-2 | 3Blue1Brown returned unrelated name/brand matches | Subject searches over videos, creator candidate extraction, bounded representative uploads, brand-term removal, profile overlap gates; noisy synthetic catalog tests |
| FR-3 | Preserve explainability and coverage | Shared text representation improved; existing recommendation tests retained, real recommendation quality requires retest |
| FR-4 | Share delta rounded before subtraction; empty summaries inconsistent | Count-based delta before rounding, consistent empty schema, deterministic keys; regression tests |
| FR-5 | Study roadmaps and broad AI filler met duration but not learning topic | Title/tag coverage, concept-oriented roadmap exclusions, minimum relevance, shortfall report and existing unsatisfied-constraint write guard; synthetic tests |
| FR-5 / security | Repeat receipt text implied another creation | Explicit idempotent receipt indicator and accurate envelope text; existing independent local approval, hash binding and durable write claims retained |
| Authentication | No convenient safe expiry diagnostics; browser opening could fail | `--status`, optional `--manual-browser`, 300-second authorization timeout, sanitized errors, mocked authenticated request refresh test |
| Quota | Local weighted count easily confused with exact Google quota | Preserve existing SQLite charges, add nullable action classification with migration; distinguish local weighted credits, external use, process-local cache and Google default buckets |
| Playlist analysis | Empty responses omitted useful fields | Consistent empty fields, nullable unknown statistics |

The stricter ranking gates may return fewer results or no results. This is intentional; do not fill requested counts with weak matches. Thresholds and weights are configurable. Metadata lexical evidence is not transcript analysis, multilingual semantic understanding or proof of educational quality. Topic/roadmap exclusion counts can overlap other constraint exclusions. Channel samples are bounded and may miss specialized older uploads; name filtering can remove a genuine subject word. Search-only profiles are labelled explicitly.

## Verification

Executed locally in Linux / Python 3.13.5, using synthetic fixtures and mocked HTTP. 148 automated tests passed (126 baseline cases, 22 additional regression cases; one existing assertion updated to track the configured weight). All five local-check steps passed. Canonical offline demo passed; 28 Second Brain notes, zero broken links; 5 skills validated; secret scanner reported zero violations. No real Google API calls, OAuth browser authorization, or Windows GUI interactions were performed for this release.

The user previously verified v1.1 live metadata, FR-3 and FR-4, private playlist creation and human rejection/approval via Claude, persistent quota and persistent receipt replay. Those observations are prior-version evidence, not fresh v1.2 acceptance. Retest actual FR-1 and FR-2 relevance and FR-5 planning, FR-3 score explanations, live automatic OAuth refresh, Windows installation and integration. Do not repeat actual playlist writes solely for testing unless necessary. GitHub CI, human skill demonstrations, empirical ranking quality/performance evaluation and complete SRS acceptance remain open. Historical legacy implementation is retained and not fully migrated.

## Quota reference and migration

Official reference checked 26 November 2026: https://developers.google.com/youtube/data/determine_quota_cost. Google documents a default separate 100 search calls per day and 10,000 units for other endpoints. The application's existing weights (100 search, 1 list, 50 insert) are conservative local credits, keeping the default combined local budget within those separate default ceilings when the application is the only consumer. They are not Google's exact metering. Legacy v1.1 charge amounts are preserved; action types on old rows remain unknown, not guessed. External usage and custom Google allocations are not discovered by the application. Cache is in-memory. Check actual Google Cloud quotas independently.

## Upgrade and live acceptance

Follow `EXECUTION_GUIDE.md`. Keep v1.1 as a backup; never include the private client JSON, token store, quota or proposal databases in a shareable archive. Do not delete the existing home-directory state or reauthorize merely for the upgrade. Reauthorization changes the receipt namespace. For refresh validation, run `python -m yt_mcp.auth.cli --status`, record expiry, make an authenticated library read after expiry, and run status again. Success plus advanced timestamps is evidence of refresh. A public video lookup or quota-status call alone is insufficient. If refresh fails, reauthorize only after recording the failure; revoke unnecessary write authorization when done.

For ranking acceptance, use the same live seeds as the earlier tests, judge returned titles and profile evidence against the topic, include additional seeds from different subject domains, record precision at the returned count and latency, and do not interpret synthetic test success as real-world ranking accuracy. No hard-coded live channel whitelist is used.
