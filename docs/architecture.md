
# Canonical Architecture — YouTube Video Intelligence MCP v1.3.1

> [!IMPORTANT]
> **Architecture status: documented design; implementation not independently verified.**
>
> This document describes the proposed v1.3.1 architecture and its intended component interactions. It is a design reference, not evidence that the described application has been implemented or deployed.
>
> At the time of this review, the repository contains no tracked application source implementation under `src/` and no tracked test modules under `tests/`. The tracked files in these directories are `.gitkeep` placeholders; a generated Python bytecode file is not evidence of a source test suite.
>
> The revised Software Requirements Specification (SRS) v0.2, dated 9 November 2026, remains the authoritative requirements source. Proposed engineering decisions and unresolved issues must not be treated as approved requirements unless the team ratifies them.
>
> **Known verification limitations:**
> - Multi-user concurrency and user-data isolation remain unverified.
> - MCP-native Agent Skill discovery remains unresolved under SRS OPEN-9.
> - Performance targets and ranking-quality evaluation remain pending evidence under OPEN-10 and OPEN-12.
> - The described database, cache, authentication and approval mechanisms are design descriptions, not verified runtime behaviour.
> - Supporting documents referenced in earlier drafts, including `data_models.md` and `evaluation_summary.md`, are not present in the current repository checkout.

## 1. Architecture Overview

### 1.1 Design basis and scope

This architecture describes the intended components of the YouTube Video Intelligence MCP Server, including:

- MCP server and tool registry.
- Input validation and structured response handling.
- Similarity, recommendation, engagement and playlist services.
- Provider abstraction for YouTube API access.
- OAuth authentication and token management.
- Quota management and caching.
- Playlist proposal storage and independent user approval.
- Recorded and fake providers for offline testing.

The corresponding application source files are not present in the current repository checkout. Therefore, these component names and behaviours have not been independently verified against executable code.

The revised SRS v0.2 defines the product as an MCP server between an AI client and YouTube. It requires the official YouTube Data API v3, a provider interface, read-only analysis operations and playlist creation only after explicit user confirmation.

The proposed transport is MCP over local stdio using protocol version `2024-11-05`. HTTP/SSE deployment and multi-tenant operation are not established as implemented capabilities. The transport and scope decisions are recorded as proposed design decisions and must be considered alongside the relevant ADRs.

### 1.2 Architectural principles

The design follows these principles:

1. **Provider isolation:** All YouTube access should pass through a provider interface.
2. **Separation of responsibilities:** MCP interface, domain services, pure business logic and external integrations should remain separate.
3. **Input validation:** Tool parameters should be validated before provider operations.
4. **Quota protection:** Workflows should estimate and reserve their expected quota before making API calls.
5. **Untrusted metadata:** Video, channel and playlist metadata must be treated as data, never as instructions.
6. **Explicit write approval:** Playlist creation must require independent user approval of a stored proposal.
7. **Offline testability:** Core logic and service interactions should be testable using recorded fixtures and fake providers.
8. **Data minimisation:** Credentials and private user data must not be exposed in repository files, fixtures or logs.

## 2. Component Architecture

The following diagram represents the proposed logical architecture. It does not establish that the components or connections have been implemented.

### 2.1 Proposed component diagram

```mermaid
flowchart TD
    C[AI Client] <-->|JSON-RPC over stdio| S[MCP Server]

    S --> R[Tool Registry and Input Validation]
    S --> K[Resources and Agent Skills]

    R --> Q[Quota Guard]
    R --> A[Authentication and Approval]
    R --> D[Domain Services FR-1 to FR-5]

    D --> X[Pure Core Business Logic]
    D --> M[Normalized Data Models]
    D --> P[Cache and Provider Interface]

    P --> L[YouTube Provider]
    P --> F[Recorded Provider and Fake Provider]

    L --> Y[Official YouTube Data API v3]

    A --> O[OAuth Token Management]

    D --> B[(Proposal Storage)]
    Q --> G[(Quota Ledger)]
```

### 2.2 Component responsibilities

| Component | Intended responsibility |
|---|---|
| MCP Server | Expose the MCP interface to an AI client |
| Tool Registry | Register tools and validate their input schemas |
| Input Validator | Reject invalid parameters before processing |
| Quota Guard | Estimate, reserve and account for quota usage |
| Authentication Manager | Handle OAuth credentials and authorization |
| Approval Component | Obtain independent approval for playlist creation |
| Domain Services | Implement similarity, recommendations, engagement and playlist workflows |
| Pure Core | Contain business logic independent of network operations |
| Normalized Models | Represent YouTube data in consistent internal structures |
| Provider Interface | Isolate all external YouTube API access |
| YouTube Provider | Perform live operations using the official YouTube Data API v3 |
| Recorded Provider | Supply sanitized recorded API responses |
| Fake Provider | Allow tests to script responses and failures |
| Cache | Reduce repeated API calls |
| Proposal Storage | Represent stored playlist proposals and their states |
| Quota Storage | Represent quota reservations, usage and accounting |

These are intended responsibilities. Actual module boundaries and implementations remain subject to source-code verification.

### 2.3 Proposed request flow

The intended read-operation flow is:

1. An AI client sends a tool request to the MCP server.
2. The tool registry identifies the requested operation.
3. The input validator checks the supplied parameters.
4. The quota guard estimates and checks the required budget.
5. The relevant domain service executes the requested operation.
6. The service obtains data through the provider interface.
7. The provider returns external data, which is normalized into internal models.
8. The service performs the required business logic.
9. The MCP server returns a structured response containing data, readable text and quota information.

For playlist creation, the process includes additional proposal validation and independent user approval before any YouTube write operation.

## 3. Functional Service Architecture

### 3.1 FR-1: Similar-video discovery

The intended Similarity Engine accepts a video URL or video ID and produces a ranked list of similar videos.

The proposed processing steps are:

1. Normalize the supplied video identifier.
2. Retrieve the seed video's metadata.
3. Generate candidate videos using metadata-based search methods.
4. Normalize candidate metadata.
5. Compute similarity scores.
6. Rank candidates in descending order.
7. Return results with scores and explanations.

The design considers these signals:

- TF-IDF cosine similarity over text features.
- Category similarity.
- Channel relationship.
- Duration closeness.
- Language similarity.

The historical design describes the following candidate weights:

| Signal | Historical proposed weight |
|---|---:|
| Text similarity | 0.750 |
| Category | 0.075 |
| Same channel | 0.025 |
| Duration | 0.075 |
| Language | 0.075 |

A text-score floor of `0.12` is also described in the earlier design.

These values are design parameters, not verified implementation defaults or ratified SRS requirements. The SRS requires configurable scoring weights rather than hard-coded logic.

### 3.2 FR-2: Similar-channel discovery

The intended Similarity Engine builds a channel profile using channel metadata and, where necessary, a sample of uploaded videos.

The proposed workflow is:

1. Resolve a channel URL, handle or channel ID.
2. Retrieve channel metadata.
3. Sample available uploads.
4. Extract title, description and other available metadata features.
5. Generate candidate channels.
6. Calculate similarity scores.
7. Return ranked channels with explanations.

The historical design describes bounded sampling, including a seed window of 150, a sample of 45, up to four searches and bounded candidate sampling.

These are proposed engineering parameters. They must be verified against the final team configuration and the SRS requirements before being treated as fixed values.

### 3.3 FR-3: Recommendations

The Recommendation Service is intended to build a taste profile from the authorized user's:

- Liked videos.
- Subscribed channels.
- Playlist contents.

The profile may use:

- Text features.
- Preferred channels.
- Preferred categories.
- Typical video-duration ranges.

Candidate videos are scored against this profile using the similarity techniques described for FR-1.

**Important restriction:** Watch history must not be used or claimed as a recommendation source. The YouTube Data API does not provide the required watch-history access.

If insufficient user data is available, the service should return an explicit not-enough-data result rather than fabricate recommendations.

### 3.4 FR-4: Engagement analysis

The Engagement Analyzer is intended to process normalized user-library records and calculate:

- Top channels by count and share.
- Top categories by count and share.
- Trends over time.
- Video-duration preferences.
- Mean and median duration.
- Duration distributions.
- Comparisons between two periods.

The SRS leaves category interpretation and time-bucket granularity as OPEN-6. The exact timestamp available for each item type must also be verified against the YouTube API.

The architecture therefore treats these details as unresolved design parameters rather than settled requirements.

### 3.5 FR-5: Playlist planning and creation

The Playlist Planner accepts structured constraints extracted by the AI client from a natural-language request.

The constraints include:

- Topic.
- Total playlist duration.
- Maximum video duration.
- Language.

The intended workflow is:

1. Discover candidate videos.
2. Normalize their metadata.
3. Apply topic and language constraints.
4. Exclude videos exceeding the maximum duration.
5. Remove duplicates.
6. Select videos to meet the requested total duration.
7. Generate a constraint report.
8. Store a proposal for user review.

The proposal should contain:

- Proposal ID.
- Creation time.
- Requested constraints.
- Selected videos.
- Total duration.
- Constraint report.
- Content hash.
- Proposal status.

The SRS leaves the exact total-duration tolerance and maximum-video-length boundary unresolved under OPEN-1.

A historical design describes exact-second calculations and a proposed 10% duration tolerance. This is not an approved SRS requirement until the team resolves OPEN-1.

An infeasible proposal must report that the constraints cannot be met. The system must not silently relax constraints.

## 4. Playlist Approval and Write Safety

### 4.1 Approval boundary

Playlist creation is the only proposed write operation in the SRS tool list.

The design separates playlist planning from playlist creation:

- `plan_playlist` performs read operations and produces a proposal.
- `create_playlist` attempts to create a playlist from an approved proposal.

The proposal must be stored, unexpired and unmodified before creation.

Video metadata must never be allowed to initiate, simulate or bypass user approval.

### 4.2 Proposed playlist sequence

The following sequence represents the intended design flow, not a verified runtime execution.

```mermaid
sequenceDiagram
    actor U as Human User
    participant C as AI Client
    participant R as Tool Registry
    participant P as Provider
    participant DB as Proposal Store
    participant A as Local Approval UI

    U->>C: Request playlist constraints
    C->>R: plan_playlist
    R->>P: Bounded read operations
    P-->>R: Candidate metadata
    R->>DB: Store proposal, hash and expiry
    R-->>C: Proposal and constraint report
    C-->>U: Present exact proposal

    U->>C: Explicit affirmative response
    C->>R: create_playlist(proposal_id, hash)

    R->>DB: Validate proposal, hash and expiry
    R->>R: Check authorization and full write quota
    R->>A: Present exact proposal for independent approval

    alt Denied or expired
        A-->>R: Approval denied
        R-->>C: Structured error; no writes
    else Approved
        A-->>R: Independent approval
        R->>DB: Claim proposal
        R->>DB: Record pending operation
        R->>P: Create playlist
        R->>P: Add playlist items
        R->>DB: Record observed outcomes
        R-->>C: Receipt or partial-failure result
        C->>R: analyze_playlist
        R-->>C: Closing analysis and receipt
    end
```

### 4.3 Proposed approval controls

The historical design describes:

- A local approval dialog or controlling terminal.
- A proposal identifier.
- A content hash to identify the exact proposal.
- Proposal expiry.
- Atomic claiming of a proposal before writing.
- Recording of individual write outcomes.
- No automatic retry of an uncertain playlist insertion.
- Blocking replay of claimed or partially completed proposals.

The historical design also describes a 90-second maximum approval window.

These details are proposed safety mechanisms. Their actual implementation and effectiveness cannot be confirmed from the current source checkout.

### 4.4 Partial failures and recovery

Playlist creation may involve multiple external API operations.

The intended design must preserve and report:

- Which playlist operations were confirmed.
- Which video insertions succeeded.
- Which insertions failed.
- Which operations have an uncertain outcome.
- Whether manual inspection is required.

An uncertain write must not be blindly retried, because the external operation may already have succeeded.

The SRS requires accurate partial-failure reporting and preservation of partially completed operation state.

## 5. Provider and Data Architecture

### 5.1 Provider abstraction

All YouTube access should pass through a provider interface.

The intended provider implementations are:

| Provider | Intended purpose |
|---|---|
| YouTubeProvider | Live access to the official YouTube Data API v3 |
| RecordedProvider | Offline execution using sanitized recorded responses |
| FakeProvider | Scripted responses and failures for tests |

The provider interface is intended to isolate external dependencies from the business logic.

The SRS requires that fixtures and mocks can replace live API dependencies, allowing components to be tested without network access.

The actual provider protocol and method definitions remain unverified because application source code is absent.

### 5.2 Normalized data models

The design calls for converting external API responses into clean internal data models before applying business logic.

The SRS identifies the following principal data entities:

**Video**
- Video ID.
- Title.
- Description.
- Tags.
- Category.
- Channel ID and title.
- Published date.
- Duration in seconds.
- Language.
- Privacy status.

**Channel**
- Channel ID.
- Title.
- Description.
- Handle.
- Topic keywords.
- Country.
- Subscriber count.
- Video count.

**User Item**
- Item kind: liked video, subscription or playlist item.
- Associated video or channel.
- Date added.

**Proposal**
- Proposal ID.
- Creation time.
- Constraints.
- Selected videos.
- Total duration in seconds.
- Constraint report.
- Content hash.
- Status.

The intended proposal states are:

- `proposed`
- `confirmed`
- `created`
- `expired`

These are logical data-model requirements. A physical database schema and its implementation have not been verified in the current repository.

### 5.3 Data retention and privacy

The design must follow the SRS data requirements:

- Personal data should be retained only as long as necessary.
- Real user data must not be stored in recorded fixtures or application logs.
- Authentication tokens and credentials must not be committed to the repository.
- Cached private user data must have a limited lifetime.
- Sensitive information must not be shared with AI tools.

The exact storage technology, retention periods and cleanup mechanisms remain subject to implementation and team verification.

## 6. Authentication and Authorization

### 6.1 Google OAuth 2.0

The intended authentication mechanism is Google OAuth 2.0.

The design should:

1. Request only the scopes required for the current operation.
2. Use read access for private-library operations.
3. Request write scope only when playlist creation requires it.
4. Store tokens safely outside the repository.
5. Return a structured re-authorization error when tokens expire or are revoked.

The SRS specifically notes that refresh tokens issued in OAuth Testing mode may expire after seven days.

The exact OAuth flow, token storage mechanism and refresh implementation cannot be confirmed in the current checkout.

### 6.2 Independent write authorization

The AI client's affirmative response is not, by itself, the independent local approval required by the proposed safety design.

The intended process validates the exact stored proposal and obtains independent approval before playlist creation.

Authorization must not be inferred from:

- Video titles.
- Descriptions.
- Tags.
- Channel metadata.
- Other external content.
- Instructions embedded in retrieved YouTube data.

## 7. Quota and Caching Architecture

### 7.1 Quota management

The Quota Guard is intended to:

1. Estimate the cost of an operation.
2. Check the remaining budget.
3. Reject workflows that exceed the available budget before making API calls.
4. Track the cost of individual requests.
5. Include quota information in tool responses.

The SRS identifies a default daily YouTube API quota of 10,000 units for a new project.

The local quota budget and Google's official API quota costs must remain separate concepts.

### 7.2 Historical local quota weights

The earlier architecture describes these local application weights:

| Operation | Historical local weight |
|---|---:|
| List operation | 1 |
| Search operation | 100 |
| Insert operation | 50 |

These weights are historical application credits, not Google's official YouTube API quota costs.

The SRS leaves the exact official method-cost table unresolved under OPEN-7. The final configuration must be checked against Google's current official documentation.

The historical design also describes a Pacific-time daily reset and a configurable local budget. These are design details that require team confirmation and implementation verification.

### 7.3 Caching

The proposed cache is intended to reduce repeated API calls and ensure that cache hits do not consume additional YouTube API quota.

Historical design notes describe:

| Cache category | Historical proposed TTL |
|---|---:|
| Public metadata | 86,400 seconds |
| Search results | 21,600 seconds |
| Private data | 900 seconds |

Private library and playlist data are described as generally excluded from caching.

These values are not established as verified runtime settings. Cache storage, lifetime and retention remain unresolved under SRS OPEN-8.

## 8. Reliability and Error Handling

### 8.1 Error handling principles

The MCP interface should return structured errors containing:

- Error code.
- Human-readable message.
- Retryable status.
- Relevant field information where applicable.
- Guidance for the user where appropriate.

The system should handle:

- Invalid parameters.
- Missing or private videos.
- Missing or unavailable channels.
- Quota exhaustion.
- Expired or revoked authorization.
- Rate limiting.
- Temporary API unavailability.
- Playlist creation failures.
- Partial playlist completion.

### 8.2 Historical reliability parameters

The earlier architecture describes these proposed settings:

| Parameter | Historical design value |
|---|---:|
| Connection timeout | 5 seconds |
| Read inactivity timeout | 15 seconds |
| Maximum read attempts | 3 |
| Exponential retry base | 500 milliseconds |
| Retry scheduling window | 20 seconds |
| Circuit breaker threshold | 3 failures |
| Circuit breaker open period | 30 seconds |

These values are historical design parameters and have not been verified against executable source code.

The design must follow the SRS reliability requirements:

- Transient failures should use bounded retries.
- Authentication failures must not be retried automatically.
- Retry limits should be configurable.
- Playlist partial-failure state should be preserved and reported.
- Unknown playlist-write outcomes must be handled conservatively.

## 9. Security Considerations

The architecture must account for the following security requirements:

1. Use only the official YouTube Data API v3.
2. Validate all tool inputs.
3. Keep credentials and tokens outside the repository.
4. Use minimum OAuth scopes.
5. Do not expose private user data in logs or fixtures.
6. Treat all external YouTube metadata as untrusted data.
7. Prevent metadata from bypassing playlist approval.
8. Require explicit confirmation for playlist creation.
9. Ensure quota checks occur before provider operations.
10. Avoid unsafe automatic retries for uncertain write operations.

The CI pipeline is expected to perform automated secret scanning.

The presence of a documented security design does not establish that these controls have been implemented or tested.

## 10. Testing Architecture

### 10.1 Offline testing

The intended architecture uses RecordedProvider and FakeProvider to support offline testing.

The SRS requires:

- Unit tests for functions, services and MCP tools.
- Integration tests for component interactions.
- End-to-end tests through the MCP interface.
- Negative tests for invalid IDs, private videos, missing tags, quota errors and authentication failures.
- Prompt-injection tests using instruction-like video metadata.
- Quota-preflight tests proving that rejected workflows make zero provider calls.

### 10.2 Required test areas

| Test area | Relevant SRS requirement |
|---|---|
| Input validation | FR-0, TQ-4 |
| Similar-video scoring | FR-1, TQ-1 |
| Similar-channel scoring | FR-2, TQ-1 |
| Recommendation logic | FR-3, TQ-1 and TQ-3 |
| Engagement analysis | FR-4, TQ-1 and TQ-3 |
| Playlist constraints | FR-5, TQ-1 and TQ-3 |
| Prompt-injection resistance | TR-2 |
| Quota preflight | TR-3 |
| Performance measurement | TR-5 |
| Multi-user isolation | TR-6 |
| Ranking evaluation | TR-7 |

### 10.3 Current verification status

The current checkout contains only `.gitkeep` placeholders under `src/` and `tests/`, with no application source implementation or tracked test modules.

A generated Python bytecode file under `tests/__pycache__/` does not establish that a source test suite exists or passes.

Therefore, the testing architecture describes required and intended test coverage. It must not be interpreted as evidence that the tests have been implemented or executed successfully.

## 11. Deployment and Scope Constraints

### 11.1 Intended deployment

The proposed deployment is a local MCP server communicating with an AI client over stdio.

The product does not define its own graphical user interface. The AI client presents information and obtains user input.

The current architecture does not establish a deployed HTTP/SSE service or multi-tenant server.

### 11.2 Multi-user considerations

The SRS includes multi-user concurrency and isolation as Should requirements under NFR-SCAL-1 and NFR-SCAL-2.

The historical design describes one local OAuth namespace and credential-session-scoped proposals.

Full multi-user support, concurrent user isolation and independently verified request correctness remain open. The current design must not claim that these requirements have been satisfied.

### 11.3 MCP protocol and client compatibility

The historical architecture identifies MCP protocol version `2024-11-05` and records Claude Desktop as a tested client.

The final protocol version and demonstration clients remain subject to SRS OPEN-11.

Client compatibility must be established through actual integration tests, not solely by documenting a protocol version.

## 12. Skills and MCP Resources

The project contains repository Agent Skills, including:

- `video-to-playlist`
- `local-check`
- `brain-ingest`
- `brain-refine`
- `brain-query`

The video-to-playlist skill is intended to guide the AI client through the following sequence:

1. Summarize the supplied video.
2. Find similar videos.
3. Prepare a playlist proposal.
4. Stop and request explicit user confirmation.
5. Create the playlist only after valid confirmation.
6. Provide closing playlist analysis.

If the seed-video summary fails or similar-video retrieval returns no results, the skill must stop and must not continue to playlist creation.

The other skills support local verification and Second Brain workflows.

**Important distinction:** Repository Agent Skills and MCP-native resources are not automatically the same thing.

SRS OPEN-9 leaves unresolved whether the video-to-playlist skill should be served by the MCP server, kept in the repository, or both. Native client discovery and actual resource registration must be verified separately.

The existence of a `SKILL.md` file does not prove that an MCP client can automatically discover or execute it.

## 13. Open Decisions and Verification Status

The following table distinguishes documented design choices from unresolved SRS issues.

| SRS issue | Topic | Current status |
|---|---|---|
| OPEN-1 | Playlist duration tolerance and maximum-length boundary | Proposed tolerance requires team ratification |
| OPEN-2 | Language, MCP SDK, test framework and linter | Historical ADR decisions require reconciliation |
| OPEN-3 | MCP transport and OAuth integration | Local stdio is the proposed design; ADR conflict requires resolution |
| OPEN-4 | Final tool names and schemas | Nine proposed tools are documented; schemas require team review |
| OPEN-5 | Default and maximum result counts | Historical defaults of 10 and 25 require team review |
| OPEN-6 | Category meaning and time-bucket granularity | Requires API verification and team agreement |
| OPEN-7 | Official YouTube API quota costs | Must be verified against current official documentation |
| OPEN-8 | Cache storage and lifetime | Historical cache settings require team decision and verification |
| OPEN-9 | Skill delivery through MCP or repository | Unresolved |
| OPEN-10 | Performance targets, coverage thresholds and live-test budget | Evidence and team targets pending |
| OPEN-11 | MCP protocol version and demonstration clients | Historical version/client claims require final confirmation |
| OPEN-12 | Ranking metric and evaluation dataset | Requires a documented dataset and team decision |

### 13.1 ADR reconciliation

The current ADR directory contains historical records with overlapping numbering and conflicting transport descriptions.

In particular:

- Earlier transport decisions describe HTTP/SSE as a secondary option.
- A later transport decision describes HTTP/SSE as deferred.
- ADR-013 is explicitly a proposed ratification of observed v1.3.1 behaviour.

These records must be preserved as historical decision evidence until the team reviews and resolves the conflicts.

ADR-013 must not be presented as an accepted decision without an actual team decision and recorded approval.

## 14. Verification Summary

The following items have been reviewed as documentation:

- Revised SRS v0.2.
- Architecture document.
- API design document.
- Proposed architecture and sequence diagrams.
- Historical ADR records.
- Repository video-to-playlist skill.
- Repository source and test directory contents.

The following items remain unverified:

- Actual MCP server implementation.
- Runtime tool registration and JSON schemas.
- Provider interface and live API implementation.
- Database and persistent quota mechanisms.
- OAuth and token-management implementation.
- Playlist approval and recovery implementation.
- Automated unit, integration and end-to-end tests.
- Full CI compliance.
- Performance and ranking evaluation.
- Native MCP skill discovery.
- Multi-user concurrency and isolation.

The architecture should be updated as implementation decisions are approved and verified. Claims of implementation or compliance should be supported by source code, tests, CI results and relevant review evidence.

## 15. Authoritative References

1. `Software_Requirements_Specification.pdf` — revised SRS v0.2, dated 9 November 2026.
2. `api.md` — proposed developer API and tool schema reference.
3. `adr/` — historical and proposed architecture decision records.
4. `diagrams/README.md` — architecture diagram package and its verification notes.
5. `../brain/resources/` — project research notes supporting the architecture and engineering decisions.

The revised SRS PDF remains authoritative for requirement wording and priorities. This architecture document describes the intended engineering design and does not replace or amend the SRS.
