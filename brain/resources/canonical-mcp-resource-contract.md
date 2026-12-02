---
title: canonical-mcp-resource-contract
date: 2026-11-27
authors: [AI assistant]
tags: [technical-research, phase5]
---

# Canonical MCP resource contract

**Requirement trace:** IF-2, NFR-COMPAT, SK-1.1, SK-3.4  
**Sources:** src/yt_mcp/server.py (resources/list, resources/read, prompts/get); docs/api.md  
**Review:** AI-authored; team review and issue/PR references pending.

## Summary
The canonical server implements JSON-RPC over stdio, advertises tools, resources and prompts, and lists five skill:// resources. Reading one returns the corresponding SKILL.md as Markdown. The prompt is a workflow request, not an approval capability. The server does not expose arbitrary local file reads or writes; a client must separately be given the relevant notes or workspace access.

## Verification and limitations
Check resources/list and all five resources/read responses in recorded mode; compare the returned text with the on-disk skill files. Client resource presentation is a separate acceptance check.

## Related knowledge
[[mcp-spec-2024-11-05]] [[index]]
