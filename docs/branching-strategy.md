# Git Branching Strategy

## 1. Purpose

This document describes the branching strategy followed by the team during the development of the YouTube Video Intelligence MCP Server.

## 2. Main Branch

- `main` is the stable branch.
- Direct commits to `main` are not permitted.
- Changes must be submitted through Pull Requests.
- Every Pull Request must receive at least one review before merging.

## 3. Working Branches

Team members should create separate branches for their tasks.

| Branch prefix | Purpose | Example |
|---|---|---|
| `feature/` | New functionality | `feature/youtube-provider` |
| `docs/` | Documentation | `docs/architecture` |
| `research/` | Research and brain notes | `research/youtube-api` |
| `test/` | Test implementation | `test/similarity-tests` |
| `fix/` | Bug fixes | `fix/invalid-video-id` |

## 4. Development Workflow

1. Select or create a GitHub Issue.
2. Create a working branch from the latest `main`.
3. Implement the assigned task.
4. Test and review your changes locally.
5. Commit changes using meaningful commit messages.
6. Push your branch to GitHub.
7. Open a Pull Request targeting `main`.
8. Another team member reviews the changes.
9. Address review comments.
10. Merge after approval and successful checks.

## 5. Team Review

- Every member must contribute meaningful commits.
- Every code, documentation, skill, and brain change must go through a Pull Request.
- At least one other team member must review each Pull Request.
- The team is responsible for all merged changes.

## 6. Branch Maintenance

After merging a Pull Request, members should update their local `main` branch before starting another task.

This strategy may be revised as the project develops.