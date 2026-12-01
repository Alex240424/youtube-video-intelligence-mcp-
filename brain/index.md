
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

### Available
- [Software Requirements Specification](../docs/Software_Requirements_Specification.pdf)
- [Requirements Traceability & Release Readiness Matrix](../docs/traceability.md)
- [Requirements Traceability CSV](../docs/traceability.csv)
- [Consolidated Evaluation Summary](../docs/evaluation_summary.md)
- [Defect and Regression Log](../docs/defect_log.md)

### Historical & Session Notes (Task 4c)
- [[ai-session-01]]
- [[ai-session-02]]
- [[ai-session-03]]
- [[phase5-stage-evidence]]
- [[stage1-requirements-review]]
- [[stage2-design-review]]
- [[stage3-testing-ci-review]]
- [[stage4-final-review]]

### Stage Integration Reviews & Governance Notes
- [[stage1-integration-review]]
- [[stage2-integration-review]]
- [[stage3-integration-review]]
- [[stage4-integration-review]]
- [[code-quality-and-linting]]
- [[quota-and-performance-governance]]
- [[security-and-compliance]]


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


### Planned — Stage 2: Design
- Architecture Documentation
- Architecture Diagrams
- Architecture Decision Records

### Planned — Later Stages
- Testing and CI Documentation
- Defect and Regression Test Reports
- Final Project Report

### Team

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
4. Link related notes using Obsidian-style links to connect related notes.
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
