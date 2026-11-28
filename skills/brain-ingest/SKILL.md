---
name: brain-ingest
description: Capture new research and project knowledge as structured notes in the team's Second Brain.
---

# Brain Ingest

## Purpose

Capture new information, research findings, technical references, and project knowledge in the YouTube Video Intelligence MCP Server's Second Brain.

## When to use

Use this skill whenever a team member:
- Researches a topic relevant to the project.
- Finds useful technical documentation or references.
- Learns an implementation detail or design concept.
- Records a meeting outcome or an important project finding.

## Workflow

1. Understand the research topic and its relevance to the project.
2. Identify the related Software Requirements Specification (SRS) requirement IDs, where applicable.
3. Record the source name and URL for externally researched information.
4. Summarise the findings in your own words.
5. Create a descriptive Markdown note.
6. Initially save new research in `brain/inbox/`.
7. Connect the note to relevant project knowledge using Obsidian wikilinks.
8. Record the research activity in `brain/log.md`.
9. Submit the changes through a Git branch and Pull Request for teammate review.

## Note format

Use this structure for each research note:

## YAML Frontmatter

Every research note must begin with YAML metadata:

```yaml
---
title: descriptive-note-title
type: research
status: inbox
date: YYYY-MM-DD
author: Your Name
requirement_ids:
  - FR-1
source:
  - Source title
---
```

Use the actual author and creation date. Include only applicable requirement IDs and sources; never invent them.

# Research Topic

## Overview
Briefly explain the topic.

## Key Findings
- Finding 1
- Finding 2
- Finding 3

## Relevance to Our Project
Explain how this topic supports the YouTube Video Intelligence MCP Server.

## Related Requirements
- FR / NFR / SK requirement IDs, if applicable.

## References
- Source title:
- URL:
- Access date:

## Related Notes
- [[Related Note 1]]
- [[Related Note 2]]

## Rules

- Use descriptive filenames in lowercase kebab-case.
- Do not copy entire articles or documentation pages.
- Preserve technical accuracy.
- Distinguish verified facts from assumptions.
- Never include API keys, OAuth secrets, access tokens, or passwords.
- Do not invent references or requirement IDs.
- Keep research notes focused on one topic.
- Every team member must contribute authored notes.
- All changes to the Second Brain must go through Pull Requests.

## Expected Output

A concise, structured Markdown research note stored in `brain/inbox/`, with relevant requirement references, sources, and links to related notes.

## Distilled Note Citation
This skill cites and complies with [[second-brain-workflow]] and [[para-structure]].
