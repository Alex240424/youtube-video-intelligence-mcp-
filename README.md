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

All 19 original task PRs are merged. The supplied main baseline is `da626f3` (PR #50, documentation cleanup); its post-merge offline CI passed. PR #51 includes the numeric-ID implementation at `dcdbdd4` and documentation reconciliation at `9f18d2d`. Offline PR CI passed on both commits. The reviewer confirmed the implementation, tests and reconciled verification counts. This status-only follow-up addresses the remaining wording clarification. Final independent approval and merge remain pending.

Start with the [execution guide](EXECUTION_GUIDE.md) for installation and recorded-mode verification. See the [final audit report](docs/final_audit_2026-12-02.md) for the new fixes, tests and outstanding release gates. Recorded-mode success does not establish final live acceptance or production readiness.

## License

To be decided by the team.