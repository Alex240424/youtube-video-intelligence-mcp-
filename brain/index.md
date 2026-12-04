# YouTube Video Intelligence MCP — Knowledge Hub

Welcome to the team's Second Brain.

This vault stores research, technical decisions, project knowledge, meeting notes, and lessons learned for the YouTube Video Intelligence MCP Server.

## Navigation

### PARA Structure

- [[projects/youtube-video-intelligence-mcp|Project Overview]]
- [[areas/README|Areas]]
- [[resources/README|Resources]]
- [[inbox/README|Inbox]]
- [[archive/README|Archive]]

## Project Documentation

### Requirements and Project Evidence

- [Software Requirements Specification](../docs/Software_Requirements_Specification.pdf)
- [SRS Markdown](../docs/srs.md)
- [Requirements Traceability Matrix](../docs/traceability.md)
- [Requirements Traceability CSV](../docs/traceability.csv)
- [Consolidated Evaluation Summary](../docs/evaluation_summary.md)
- [Defect and Regression Log](../docs/defect_log.md)
- [Development Plan](../docs/development_plan.md)
- [GitHub Handoff](../docs/github_handoff.md)
- [User Guide](../docs/user_guide.md)
- [API Documentation](../docs/api.md)

### Architecture and Design

- [Canonical Architecture Document](../docs/architecture.md) — documented design; implementation claims must be checked against current source and tests.
- [Data Models](../docs/data_models.md)
- [Architecture Diagrams and Sources](../docs/diagrams/README.md)
- [ADR Catalogue](../docs/adr/README.md) — canonical ADRs 013–018 are proposed for human ratification; historical ADR files are retained separately.
- [Implementation Boundaries](../docs/implementation-boundaries.md)

### Testing, CI and Verification

- [Phase 4 Verification](../docs/phase4_verification.txt)
- [Phase 5 Verification](../docs/phase5_verification.txt)
- [Phase 5 Skill Evaluations](../docs/phase5_skill_evaluations.md)
- [Phase 6 Evaluation Report](../docs/phase6_evaluation_report.md)
- [Phase 7 Status](../docs/phase7_status.md)
- [Phase 7 Verification](../docs/phase7_verification.txt)
- [Phase 4 Skill Evaluations](../docs/phase4_skill_evaluations.md)
- [Phase 5 Brain Query Evidence](../docs/phase5_brain_query.md)
- [Phase 5 Client Guide](../docs/phase5_client_guide.md)
- [Repair Notes](../docs/repair-notes.md)

### Stage Reviews and Governance

- [[stage1-requirements-review]]
- [[stage1-integration-review]]
- [[stage2-design-review]]
- [[stage2-integration-review]]
- [[stage3-testing-ci-review]]
- [[stage3-integration-review]]
- [[stage4-final-review]]
- [[stage4-integration-review]]

### Historical and Session Notes

- [[ai-session-01]]
- [[ai-session-02]]
- [[ai-session-03]]
- [[phase5-stage-evidence]]

## Research Resource Index

### MCP and Architecture

- [[mcp-spec-2024-11-05]]
- [[canonical-mcp-resource-contract]]
- [[provider-interface]]
- [[agent-skills-format]]

### Video and Channel Intelligence

- [[similarity-techniques]]
- [[canonical-video-relevance]]
- [[channel-subject-discovery]]
- [[engagement-metrics]]

### Playlist Planning and Safety

- [[iso8601-durations]]
- [[playlist-constraint-satisfaction]]
- [[playlist-duration-selection]]
- [[playlist-approval-invariant]]
- [[hash-bound-proposals]]
- [[write-outcome-recovery]]

### Security and Authentication

- [[oauth-scopes]]
- [[oauth-refresh-and-local-state]]
- [[prompt-injection]]
- [[untrusted-data-policy]]
- [[strict-preflight-validation]]
- [[youtube-signup-required]]

### Quota, Performance and Reliability

- [[quota-costs]]
- [[quota-ledger-and-cache]]
- [[reliability-and-evaluation-gates]]

### Second Brain and Development Workflow

- [[para-structure]]
- [[second-brain-workflow]]
- [[local-check]]

## Outstanding Documentation and Acceptance Work

- Final consolidated project report and submission bundle.
- Human ratification of proposed canonical ADRs.
- Formal team acceptance of performance and ranking targets.
- Broader live validation and final MCP client demonstration.
- Independent review and acceptance of Task 4d / PR #49.
- Release approval and release tag.

The existence of design, test, evaluation or governance documents does not itself establish implementation verification, team ratification, independent review or release readiness.

## Team

| Member | Responsibility |
|---|---|
| Boyina Saketh | Team Lead and MCP Integration |
| KYS Yaswanth | YouTube Data API and Authentication |
| Repalle Dhanush | Similarity, Recommendations and Engagement Analysis |
| Anish Nagabundi | Playlist, Testing and Documentation |

## Knowledge Management Rules

1. Add new research to `brain/inbox/` first.
2. Process research into the appropriate PARA folder.
3. Use descriptive Markdown filenames.
4. Link related notes using Obsidian-style links.
5. Reference relevant requirement IDs (FR, NFR, SK).
6. Record important project activities in [[log]].
7. Submit brain changes through GitHub pull requests.

## Project Requirements

- Use only the official YouTube Data API v3.
- Do not scrape YouTube.
- Keep credentials and OAuth tokens outside the repository.
- Use fixtures and mocks for ordinary CI tests.
- Require explicit confirmation before playlist creation.

---

**Project:** YouTube Video Intelligence MCP Server
**Repository:** https://github.com/Alex240424/youtube-video-intelligence-mcp-
**Vault:** brain/

- [[ai-session-04]] — 4 December submission audit and remaining review gates.
