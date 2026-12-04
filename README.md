# YouTube Video Intelligence MCP Server

An AI-assisted YouTube video discovery, analysis, recommendation and playlist management system built using the Model Context Protocol (MCP).

## Project Overview

The YouTube Video Intelligence MCP Server allows an AI client to interact with YouTube through structured MCP tools.

The system uses the official YouTube Data API v3 to retrieve video and channel metadata, identify similar content, analyze engagement and prepare playlists.

Playlist creation requires explicit user confirmation.

## Key Features

- Retrieve YouTube video details.
- Find similar videos.
- Find similar channels.
- Recommend videos.
- Analyze engagement.
- Plan playlists based on user constraints.
- Create playlists after explicit confirmation.
- Analyze playlists.
- Track API quota usage.

## Project Constraints

- Use only the official YouTube Data API v3.
- No YouTube scraping or unofficial APIs.
- OAuth 2.0 for user-specific operations.
- Never commit API keys, OAuth secrets or tokens.
- Use fixtures and mocks for ordinary CI tests.

## Repository Structure

```text
.
├── .github/
│   └── workflows/
├── brain/
│   ├── inbox/
│   ├── projects/
│   ├── areas/
│   ├── resources/
│   ├── archive/
│   ├── index.md
│   └── log.md
├── docs/
│   ├── Software_Requirements_Specification.pdf
│   └── implementation-boundaries.md
├── skills/
├── src/
├── tests/
├── .gitignore
└── AGENTS.md
```

## Team Members

| Member | Responsibility |
|---|---|
| Boyina Saketh | Team Lead and MCP Integration |
| KYS Yaswanth | YouTube Data API and Authentication |
| Repalle Dhanush | Similarity, Recommendations and Engagement |
| Anish Nagubandi | Playlist, Testing and Documentation |

## Development Stages

1. Requirements and project setup.
2. Architecture and design.
3. Testing and continuous integration.
4. Final review and demonstration.

## Documentation

- [Software Requirements Specification](docs/Software_Requirements_Specification.pdf)
- [Implementation Boundaries](docs/implementation-boundaries.md)
- [Team Development Rules](AGENTS.md)
- [Second Brain Knowledge Hub](brain/index.md)

## Project Status

**4 December 2026 — corrected academic submission candidate (v1.3.1 runtime; unreleased changes).** The supplied Git archive identifies commit `8ced628625469a47d2eb3514f5e3cde9cac7cf8f`. The archive's historical GitHub evidence is retained; remote approval, merge, CI and release tag were not independently verified in this audit.

Start with [SUBMISSION.md](SUBMISSION.md), then the [execution guide](EXECUTION_GUIDE.md). See the [current audit](docs/submission_audit_2026-12-04.md) for reproduced fixes, fresh offline checks and unresolved acceptance requirements. The [2 December report](docs/final_audit_2026-12-02.md) is historical evidence. Recorded-mode success does not establish live acceptance or production readiness.

## License

No public license has been granted in the supplied project; retain this academic submission privately unless the team authorizes distribution.