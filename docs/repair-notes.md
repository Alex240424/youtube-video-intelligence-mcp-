# Repair notes

Canonical runtime repairs: schema validation, conservative preflight quota reservation, live HTTP attempt charging, independent terminal confirmation, stored-token scope checks, explicit OAuth CLI, fixture membership and metadata corrections, FR-3 playlist and subscription profile features, FR-4 playlist metadata, partial progress reporting, bounded read retries, MCP notification/prompt support and skill URI allowlist. CLI and demonstration now target the canonical implementation. Added regression tests in `tests/test_canonical_regressions.py`. See EXECUTION_GUIDE.md for limits; the previous SPEC and historical documents are retained, not asserted fully implemented. No live calls were made during the repair.


For the subsequent v1.1 consolidated repairs, evidence and outstanding limitations, see [v1.1 repair report](v1_1_repair_report.md).
