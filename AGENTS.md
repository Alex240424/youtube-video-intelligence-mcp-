
# AGENTS.md

## 1. Project Overview

This repository contains the YouTube Video Intelligence MCP Server.

The project provides AI-assisted YouTube video discovery, similarity analysis, recommendations, engagement analysis, and playlist management through the Model Context Protocol (MCP).

## 2. General Development Rules

- Follow the Software Requirements Specification (SRS).
- Keep the code modular, readable, and maintainable.
- Use meaningful names for files, functions, variables, and classes.
- Avoid unnecessary duplication.
- Document important implementation decisions.
- Do not introduce features that are outside the agreed project scope without team discussion.

## 3. YouTube API Rules

- Use only the official YouTube Data API v3.
- Do not scrape YouTube.
- Keep API keys, OAuth credentials, and tokens outside the repository.
- Never commit secrets or credentials.
- Use OAuth 2.0 for operations requiring user-specific access or playlist write permissions.

## 4. Architecture Rules

- Access YouTube through a provider interface.
- Maintain separate implementations for:
  - YouTubeProvider
  - RecordedProvider
  - FakeProvider
- Keep MCP tool definitions separate from business logic.
- Separate read operations from write operations.
- Require explicit user confirmation before playlist creation.

## 5. Testing Rules

- Use mocks and fixtures for ordinary CI tests.
- Do not make live YouTube API calls in ordinary pull-request CI.
- Add regression tests for significant defects.
- Test error handling and input validation.

## 6. Git and GitHub Workflow

- Use meaningful commit messages.
- Create feature branches instead of directly developing on main.
- Track tasks and defects using GitHub Issues.
- Submit changes through Pull Requests.
- Require at least one review before merging.
- Keep the main branch stable.

## 7. Second Brain Rules

- Store project knowledge inside brain/.
- Follow the PARA folder structure.
- Use Obsidian wikilinks for related notes.
- Reference relevant requirement IDs (FR, NFR, SK).
- Use brain-ingest to add research notes.
- Submit brain changes through Pull Requests.
- Every ADR and skill must cite at least one distilled brain note.

## 8. Security Rules

- Never commit passwords, API keys, OAuth secrets, or access tokens.
- Use environment variables for sensitive configuration.
- Keep credentials outside version control.
- Do not expose private user information in logs.

## 9. Documentation Rules

- Update relevant documentation when requirements or implementation change.
- Record significant architectural decisions as ADRs.
- Keep research notes linked to project requirements.
- Maintain testing and defect documentation.

## 10. Definition of Done

A task is complete when:

- Implementation meets its requirements.
- Relevant tests pass.
- Documentation is updated.
- No secrets are committed.
- Changes are submitted through a Pull Request.
- At least one teammate reviews the Pull Request.
