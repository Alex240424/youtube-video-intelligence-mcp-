# Brain-query demonstration (actual ChatGPT reading of stored notes)

Date: 2026-11-27. This is a grounded query executed by the authoring assistant on the updated local vault, not a Claude transcript.

**Question:** Why is a proposal hash insufficient to authorize a YouTube playlist write? What happens after a lost API response? Which compliance evidence is still missing?

**Retrieved notes:** `brain/index.md`, `brain/resources/playlist-approval-invariant.md`, `brain/resources/hash-bound-proposals.md`, `brain/resources/write-outcome-recovery.md`, `brain/resources/oauth-refresh-and-local-state.md`, `brain/resources/reliability-and-evaluation-gates.md`, `brain/projects/phase5-stage-evidence.md`.

**Answer:** The SHA-256 hash binds the local authorization namespace, constraints and ordered IDs, ensuring that the reviewed proposal matches stored content. It is not a secret or an authorization token by itself. The client must obtain explicit chat consent and the local server must obtain separate human approval; it checks ownership, expiry and scope. [[playlist-approval-invariant]] supersedes the old sorted-ID example in [[hash-bound-proposals]]. Source: `src/yt_mcp/models/proposal.py`, `src/yt_mcp/approval.py` and `skills/video-to-playlist/SKILL.md`.

When a write response is lost, the durable journal preserves the uncertain result. The server distinguishes confirmed additions, failed items, unknown items and unattempted items; it must not blindly repeat the write. A retained receipt can be inspected using `analyze_playlist`. The user must inspect YouTube before any further write. [[write-outcome-recovery]]; source: `src/yt_mcp/services/persistent_proposals.py`, `src/yt_mcp/tools/registry.py`.

OAuth renews local authorization; it does not substitute for independent playlist approval. [[oauth-refresh-and-local-state]]. Final-version live product-skill evidence, measured performance, ranking evaluation, multi-user scope, remote CI, reviewed PRs and member contributions remain unverified. [[reliability-and-evaluation-gates]], [[phase5-stage-evidence]].

**Draft decision for team review (not a new accepted ADR):** Keep the local approval and durable write journal independent of the AI client. On ambiguous outcomes stop and require reconciliation; record evidence in the skill evaluation. Trace: FR-5, CON-8, NFR-REL-3/6. Link this draft to the actual issue/PR only once created.

**Expected:** Cite stored notes, distinguish old/current implementation, identify missing evidence, and draft an engineering decision grounded in the vault. **Actual:** Answer above includes all four. **Result:** Pass for this authoring-assistant demonstration. Independent Claude live query pending.
