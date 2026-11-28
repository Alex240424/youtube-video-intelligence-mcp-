# Stage 2 Architecture Diagrams — YouTube Video Intelligence MCP v1.3.1

**Status:** Design documentation; implementation and team acceptance not independently verified.

This directory contains six main architecture diagrams, eleven standalone sequence-diagram section views, two supplementary diagrams, and editable SVG source files.

The diagrams describe the intended v1.3.1 architecture and workflows. They are design references, not evidence that the corresponding application components have been implemented, deployed, or tested.

The diagram package describes the six main PNGs as replacements for six identically named images in the supplied `diagrams-stage2.zip` archive. They were rebuilt as high-resolution technical drawings rather than pixel edits of the original exports. The matching SVG files in `sources/` are provided for future editing.

`sequence-sections/` contains eleven standalone views derived from the three full sequence diagrams.

`supplementary/` contains the component architecture and logical ER/persistence diagrams.

## 1. Main diagrams and documented corrections

| Diagram | Main design coverage |
|---|---|
| `dataflow-diagram-level-0.png` | System context, external actors, YouTube API, Google OAuth endpoint, local human approval and MCP client interaction. |
| `dataflow-diagram-level-1.png` | Internal process decomposition, quota and authorization gates, provider abstraction, persistence, playlist planning and analytics. |
| `sequence-diagram-read-intelligence.png` | FR-1 through FR-4 read and intelligence workflows, candidate sampling, bounded library analysis, quota reservation and request accounting. |
| `sequence-diagram-error-boundaries.png` | Error handling, local-budget rejection, upstream quota failures, account-channel prechecks and OAuth renewal boundaries. |
| `sequence-diagram-skill-workflow.png` | Client-side skill procedure, mandatory stop conditions, proposal creation, independent local approval, write journaling and partial/uncertain outcomes. |
| `use-case-diagram.png` | Nine proposed MCP tools, external actors, client-side skill and CI boundaries. |

The diagrams use simplified UML-style and data-flow representations to communicate design intent. They should not be interpreted as complete runtime call traces, literal function signatures, or machine-verified UML specifications.

## 2. Supplementary diagrams

| Diagram | Purpose |
|---|---|
| `supplementary/component-architecture-diagram.png` | Shows the intended component boundaries, including the MCP interface, registry, services, providers, authentication, quota and approval responsibilities. |
| `supplementary/logical-er-diagram.png` | Illustrates the logical data and persistence relationships described by the design. It does not assert the existence of physical video/channel tables or foreign keys. |

The logical ER diagram is a conceptual data model. It must not be treated as proof of the actual database schema.

## 3. Editable sources and section views

- `sources/` contains the editable SVG counterparts.
- `sequence-sections/` contains eleven standalone sequence-diagram views.
- The PNG files are suitable for inclusion in reports and documentation.
- The SVG files are intended for future diagram revisions.

When editing a diagram, keep its PNG and SVG versions consistent.

## 4. Source basis and verification limitations

The original diagram package identifies the following intended source paths:

- `src/yt_mcp/tools/definitions.py`
- `src/yt_mcp/tools/registry.py`
- `src/yt_mcp/models/envelope.py`
- `src/yt_mcp/models/proposal.py`
- `src/yt_mcp/services/planner.py`
- `src/yt_mcp/services/similar_channels.py`
- `src/yt_mcp/services/recommendation.py`
- `src/yt_mcp/services/engagement.py`
- `src/yt_mcp/services/playlist_analysis.py`
- `src/yt_mcp/services/persistent_proposals.py`
- `src/yt_mcp/services/persistent_quota.py`
- `src/yt_mcp/providers/live.py`
- `src/yt_mcp/auth/refresh.py`
- `src/yt_mcp/approval.py`

However, these application source files are not present in the current repository checkout. The tracked `src/` content currently consists of `.gitkeep`.

Consequently:

1. The proposed component names and interactions cannot be independently matched against application implementation.
2. The nine tool schemas cannot be confirmed against a deployed MCP registry.
3. The persistence, OAuth, quota and approval flows remain documented design claims.
4. The sequence diagrams do not establish that the depicted workflows execute successfully.
5. The diagrams must be reconc