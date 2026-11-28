# ADR-015: Proposal integrity, independent approval and write recovery

Status: Proposed ratification of observed v1.3.1 behavior (27 November 2026). AI-assisted draft; actual team decision, issue and reviewed PR pending.

Requirements: FR-5, NFR-SEC-4, NFR-REL-3/6; OPEN-1.

Context: earlier ADR files have conflicting numbering and sometimes superseded implementation details. This record documents current code/evidence without retroactively accepting a decision.

## Decision
Use exact seconds and 10% tolerance. Hash binds namespace, constraints and ordered IDs, not authorization. Local Tk or controlling terminal approval; fail closed. Reserve full write budget, atomic claim, journal intent and outcomes. Same completed proposal replay returns receipt; partial/claimed IDs blocked; new proposals not globally deduplicated.

## Consequences and review
Use this as the current behavior description; review against the original revised SRS. No claim of complete acceptance. Source/evidence: approval.py; services/persistent_proposals.py; services/planner.py; tests/test_phase4_compliance.py.

Brain: [[playlist-approval-invariant]].
