# ADR-016: Canonical OAuth, Quota and Cache Boundaries

**Status:** Proposed\
**Date:** 2026-11-28\
**Deciders:** Pending team review\
**Related Decision Files:** `003-quota-cost-table.md` (quota), `004-oauth-scope-selection.md` (OAuth), `006-quota-cost-table.md` (application credits), `007-cache-storage-and-ttl.md` (cache), `009-cache-architecture-and-ttls.md` (cache), `010-provider-protocol-and-recorded-provider.md` (provider).

**Numbering note:** `003-mcp-transport-and-oauth.md` is a separate transport decision that also uses ADR-003. References in this document identify decisions by filename to avoid ambiguity.

**Distilled Brain Notes:** [[oauth-scopes]], [[oauth-refresh-and-local-state]], [[quota-costs]], [[quota-ledger-and-cache]]

## Context

The provider, OAuth, quota, and cache decisions are documented across
multiple ADRs and research notes. Historical proposals contain conflicting
values and implementation descriptions.

Inspection of the reviewer-identified v1.3.1 reference source tree
provides implementation evidence for OAuth scope selection, quota
accounting, and cache behaviour.

This ADR reconciles those historical proposals with the inspected
reference implementation. It distinguishes reference-source findings
from implementation and test evidence in the integrated team repository.

This ADR remains Proposed pending team review and approval.

## Decision Proposal

### 1. Provider Boundary

The provider abstraction isolates YouTube Data API access from
MCP-facing application logic.

Provider protocol and testing decisions are documented separately
in ADR-010.

The inspected reference runtime contains live, recorded, and fake
provider implementations. The server wraps the selected provider
with the cache layer and selects quota accounting according to
the provider mode.

Relevant reference source paths:

- `src/yt_mcp/providers/base.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/providers/recorded.py`
- `src/yt_mcp/providers/fake.py`
- `src/yt_mcp/server.py`

These paths establish reference-tree evidence, not proof that
the same implementation is integrated and operational in the
team repository.

### 2. OAuth Scope Boundary

The historical OAuth design records `youtube.readonly` for read
access and `youtube` for playlist write access.

The inspected reference runtime establishes the following
scope configuration:

| Use case | Reference scope | Evidence |
|---|---|---|
| Ordinary authorized reads | `https://www.googleapis.com/auth/youtube.readonly` | `src/yt_mcp/auth/scope_manager.py` |
| Explicit playlist write permission | `https://www.googleapis.com/auth/youtube.force-ssl` | `src/yt_mcp/auth/scope_manager.py`, `src/yt_mcp/auth/cli.py` |
| Historical write-scope proposal | `https://www.googleapis.com/auth/youtube` | Historical ADR and research notes |

The reference CLI requests the read scope by default. It selects
the write scope only when the explicit `--write` option is supplied.

The inspected tool scope mapping requires write authorization
for `create_playlist`. It maps `recommend_videos` and
`analyze_engagement` to the read scope.

The historical `youtube` scope is retained for traceability.
It is not the write scope selected by the inspected reference
configuration.

The reference CLI uses Google's installed-application OAuth flow
with a local browser loopback callback and stores authorization
outside the project repository. It advises restarting the server
after authorization.

#### Expired authorization and reauthorization

The reference runtime uses the structured error code `AUTH_EXPIRED`.

Relevant implementation paths:

- `src/yt_mcp/auth/refresh.py`
- `src/yt_mcp/auth/cli.py`
- `src/yt_mcp/models/envelope.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/tools/registry.py`

The refresh implementation checks the stored session and granted
scopes. It attempts automatic refresh when the token is expired
and the required refresh information is available.

Missing refresh credentials, changed authorization state, rejected
refresh requests, or other refresh failures produce `AUTH_EXPIRED`.

The error envelope provides a reauthorization next step:

`python -m yt_mcp.auth.cli --client-secrets PATH`

`AUTH_EXPIRED` is non-retryable by default. The live provider also
maps HTTP 401 responses to `AUTH_EXPIRED`. The inspected code does
not establish an unconditional refresh-and-retry cycle after every
HTTP 401.

A seven-day refresh-token expiry condition associated with an
external OAuth application in Testing status must not be generalized
to every OAuth application or token.

### 3. Google API Quota and Application Credits

Two separate accounting concepts must be maintained.

#### Google API quota

| API method category | Documented Google quota cost |
|---|---:|
| Common list methods, such as `videos.list` and `channels.list` | 1 unit |
| Playlist insert methods, including `playlists.insert` | 50 units |
| `search.list` | 1 unit per call; separate bucket |
| `videos.insert` | 1 unit per call; separate bucket |

The documented default daily quota allocations are:

- `search.list`: 100 calls per day, at 1 unit per call.
- `videos.insert`: 100 calls per day, at 1 unit per call.
- All other endpoints combined: 10,000 units per day.

These are separate quota allocations. The two method-specific
buckets must not be treated as part of the shared 10,000-unit
bucket. Default allocations are subject to change.

The reference configuration records Google quota reference values
separately from local application credits:

- `config.toml` — `[quota.google_reference]`

#### Historical application-level credits

| Operation category | Historical local credits |
|---|---:|
| List operations | 1 |
| Search operations | 100 |
| Insert operations | 50 |

The historical local application budget is 10,000 credits per day.
These credits are a conservative local application budget; they
are not Google's actual API quota units or a measurement of
remaining Google Cloud quota.

The reference configuration records the local weights under
`[quota.costs]` in `config.toml`.

#### Reference runtime accounting

The inspected reference runtime has two accounting modes:

| Runtime mode | Accounting implementation | Persistence |
|---|---|---|
| Live `YouTubeProvider` | `PersistentQuotaGuard` | SQLite |
| Recorded provider and explicitly injected providers | `QuotaGuard` | In-memory |

Relevant source paths:

- `src/yt_mcp/server.py`
- `src/yt_mcp/services/persistent_quota.py`
- `src/yt_mcp/services/quota_guard.py`
- `src/yt_mcp/tools/registry.py`
- `config.toml`

The live server selects `PersistentQuotaGuard` for its normal
live provider and stores its SQLite ledger at:

`~/.config/yt_mcp/quota.sqlite3`

Recorded mode uses the in-memory `QuotaGuard`. Its accounting
state is process-local and is not durable across process restarts.

#### Reservation and charging sequence

The inspected registry and persistent guard implement the following
sequence for live workflows:

1. The registry estimates the workflow cost and reserves budget
   before executing the handler.
2. The registry installs its HTTP quota hook on the live provider.
3. Before each HTTP attempt, the hook calls `charge_attempt`.
4. The persistent guard records the attempt durably in SQLite
   before network I/O.
5. Failed attempts and retries are also charged as attempts.
6. The registry commits the reservation after the workflow.
7. If the durable charged amount and committed amount disagree,
   the persistent guard fails closed and retains the reservation
   conservatively.

The SQLite implementation uses transactions, including
`BEGIN IMMEDIATE`, to coordinate local processes. Transactions
commit on success and roll back on exceptions.

An abandoned reservation is held conservatively rather than
assuming that no request was made.

The persistent quota day is calculated in the
`America/Los_Angeles` timezone and resets at midnight Pacific Time.

The status response identifies the accounting basis as
`persistent_local_http_attempts`, sets external usage to false,
and identifies the units as `conservative_local_budget_credits`.

This ledger therefore measures the application's own classified
HTTP attempts. It does not include API usage made outside this
application.

### 4. Cache Boundary

Historical cache proposals conflict:

| Data category | ADR-007 | ADR-009 | Inspected reference configuration |
|---|---:|---:|---:|
| Public metadata | 1 hour | 24 hours | 24 hours |
| Search results | 30 minutes | 6 hours | 6 hours |
| Private data | 5 minutes | 15 minutes | 15 minutes parameter |

The inspected reference configuration in `config.toml` establishes:

| Configuration | Value | Duration |
|---|---:|---:|
| `public_ttl_seconds` | 86400 | 24 hours |
| `search_ttl_seconds` | 21600 | 6 hours |
| `private_ttl_seconds` | 900 | 15 minutes |

#### Storage and key design

The reference implementation uses `MemoryCache` in
`src/yt_mcp/providers/cache.py`.

- The cache is an in-memory dictionary-backed store.
- Cache keys are derived from canonical JSON input using SHA-256.
- The resulting digest is truncated to 16 hexadecimal characters.
- Expired entries are removed by expiry cleanup.
- The inspected implementation does not establish an LRU policy.
- The inspected server configures the cache using the TTL values
  from `config.toml`.

The reference implementation does not establish SQLite as the
cache storage backend. SQLite persistence belongs to the live
quota ledger, not the cache.

#### Privacy and invalidation behaviour

The integrated development branch removes the blanket OAuth-only
cache restriction only for verified public video metadata. This does not mean that all
OAuth responses are safe to cache.

Video metadata is eligible for the shared public cache only when the
response is non-empty, contains every requested video ID, and every
returned video has an explicitly confirmed `public` privacy status.
Empty, partial, private, unlisted, and unknown-privacy responses are
not cached. OAuth-only channel and search responses remain uncached;
other existing private-data exclusions are unchanged.

This is an implementation change under review. It must be distinguished
from the historical reference-runtime behaviour described above and
must be verified by the integrated regression tests before approval.

For live providers:

- Public metadata uses the public TTL.
- Search results use the search TTL.
- Potentially private playlist-item responses are not cached.
- Account-specific library methods such as own playlists,
  liked items, subscriptions, and own-channel responses are
  passed through without caching.

For recorded providers, playlist-item results may be cached
using the private TTL.

The cache is cleared after a successful playlist-item insertion
operation.

A `purge_private(user_ns)` method exists, but inspection of the
reference source does not establish an active caller for it.
It must not be described as an automatically executed invalidation
mechanism.

Relevant reference source paths:

- `config.toml`
- `src/yt_mcp/providers/cache.py`
- `src/yt_mcp/server.py`

### 5. Requirement Traceability

This ADR provides evidence and a consolidated decision proposal
for the following open SRS items:

| SRS item | Subject | ADR-016 relationship | Reference evidence |
|---|---|---|---|
| OPEN-7 | Local quota weights and distinction from Google quota | Sections 3 and 5 reconcile local credits, Google quota references, reservation, charging, persistence, and reset behaviour | `config.toml`, `src/yt_mcp/services/persistent_quota.py`, `src/yt_mcp/services/quota_guard.py`, `src/yt_mcp/tools/registry.py`, `src/yt_mcp/server.py` |
| OPEN-8 | Cache storage, TTL, privacy, persistence and recovery | Sections 4 and 5 reconcile historical cache proposals with the reference in-memory cache and private-data policy | `config.toml`, `src/yt_mcp/providers/cache.py`, `src/yt_mcp/server.py` |

The SRS companion at `docs/srs.md` should retain OPEN-7 and
OPEN-8 until the team verifies the integrated implementation,
tests, recovery behaviour, and retention requirements.

The revised SRS PDF remains the authoritative requirements
artifact. This Markdown companion records the working
reconciliation and traceability status.

### 6. Evidence and Verification Boundary

The findings in this ADR were inspected in the
reviewer-identified v1.3.1 reference source tree.

Reference-source evidence establishes the described source
configuration and code paths. It does not independently establish
that these files are present, integrated, or operational in the
team repository.

The following still require verification in the integrated
team repository:

- Provider implementation and API-call behaviour.
- OAuth scope configuration, CLI behaviour, token storage,
  refresh, and error mapping.
- Local quota configuration, enforcement, persistence,
  recovery, and daily reset behaviour.
- Cache backend, TTL configuration, invalidation, and privacy
  handling.
- Automated tests, offline CI behaviour, and test coverage
  for these components.
- Alignment of the integrated implementation with the
  revised SRS and approved ADRs.

Research notes and historical ADRs provide design evidence,
not proof of current integrated runtime behaviour.

## Consequences

- Google API quota costs remain distinct from local application
  credits.
- Live reference workflows use persistent local HTTP-attempt
  accounting; recorded workflows use in-memory accounting.
- OAuth read and write permissions remain explicitly differentiated.
- The historical `youtube` write scope remains traceable without
  being misrepresented as the inspected reference write scope.
- The cache policy is grounded in the inspected reference
  configuration and implementation rather than selecting one
  historical proposal without evidence.
- Private live account responses are not retained in the
  reference cache.
- Reference-runtime findings remain distinct from integrated
  repository verification.
- OPEN-7 and OPEN-8 remain traceable to this ADR until the
  integrated implementation and its tests are verified.
- This ADR remains Proposed until the team reviews and explicitly
  approves the consolidated decisions.

## References

Project decision and research notes:

- `docs/adr/003-quota-cost-table.md`
- `docs/adr/004-oauth-scope-selection.md`
- `docs/adr/006-quota-cost-table.md`
- `docs/adr/007-cache-storage-and-ttl.md`
- `docs/adr/009-cache-architecture-and-ttls.md`
- `docs/adr/010-provider-protocol-and-recorded-provider.md`
- `docs/srs.md`
- `brain/resources/oauth-scopes.md`
- `brain/resources/oauth-refresh-and-local-state.md`
- `brain/resources/quota-costs.md`
- `brain/resources/quota-ledger-and-cache.md`

Reference implementation evidence:

- `config.toml`
- `src/yt_mcp/auth/scope_manager.py`
- `src/yt_mcp/auth/cli.py`
- `src/yt_mcp/auth/refresh.py`
- `src/yt_mcp/models/envelope.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/providers/cache.py`
- `src/yt_mcp/services/persistent_quota.py`
- `src/yt_mcp/services/quota_guard.py`
- `src/yt_mcp/tools/registry.py`
- `src/yt_mcp/server.py`

Official documentation:

- https://developers.google.com/youtube/v3/determine_quota_cost
- https://developers.google.com/youtube/v3/guides/authentication
- https://developers.google.com/identity/protocols/oauth2
