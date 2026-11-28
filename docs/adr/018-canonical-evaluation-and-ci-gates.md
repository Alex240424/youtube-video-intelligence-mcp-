# ADR-018: Evaluation and CI gates

Status: Proposed ratification of observed v1.3.1 behavior (27 November 2026). AI-assisted draft; actual team decision, issue and reviewed PR pending.

Requirements: NFR-PERF, NFR-ACC, TR-5–7, PR-9/10; OPEN-10/12.

Context: earlier ADR files have conflicting numbering and sometimes superseded implementation details. This record documents current code/evidence without retroactively accepting a decision.

## Decision
Use recorded cold/warm paired benchmark, one-pair live pilot, fixed-slot P@K and returned precision, separate fixtures/live, mock concurrency. Team agreement on targets and labels pending. PR CI offline; separate live key-only public metadata workflow. Actual remote runs and reviews required.

## Consequences and review
Use this as the current behavior description; review against the original revised SRS. No claim of complete acceptance. Source/evidence: evaluation/; tests/test_phase6_evaluation.py; .github/workflows/; docs/evaluation_summary.md.

Brain: [[reliability-and-evaluation-gates]].
