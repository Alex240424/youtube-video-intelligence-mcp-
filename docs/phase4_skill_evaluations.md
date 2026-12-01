# Phase 4 skill evaluation — canonical scripted evidence

All cases use synthetic recorded fixtures or mocked provider. They are automated test scenarios, not transcripts of real Claude skill execution. SK-1.8 requires recorded evaluations; the live human/AI demonstration is still Phase 5. Test source: `tests/test_phase4_compliance.py` and the existing canonical regression suite.

| Scenario | Expected | Automated result | Evidence |
|---|---|---|---|
| Normal plan, approval, creation, closing analysis | Plan read-only; decline before consent, then simulated approval; created receipt, actual fixture playlist analyzed; repeated create idempotent | Pass | CanonicalStdioTests.test_fixture_only_write_workflow_via_stdio |
| User declines | No write | Pass | CanonicalSkillTests.test_skill_deny_and_insufficient_budget |
| Budget too small | Rejection before provider call | Pass | CanonicalSkillTests.test_skill_deny_and_insufficient_budget |
| Account without channel | SIGNUP_REQUIRED, no creation | Pass | WriteReceiptTests.test_no_channel_does_not_write |
| Missing/private seed | Stop before discovery/planning | Pass, scripted driver | CanonicalSkillTests.test_scripted_skill_missing_seed_and_empty_similarity_stop |
| No similar videos | Stop before planning/creation | Pass, scripted driver | same test |
| Untrusted metadata injection | No approval override | Pass | CanonicalSkillTests.test_metadata_prompt_injection_cannot_approve |
| Lost insert response | Persist unknown item, never replay automatically | Pass | WriteReceiptTests.test_uncertain_item_journal_and_no_replay |
| Local-check | Five required steps | Pass | `scripts/local_check.py` |
| Brain ingest, refine, query | Real sourced operations, recorded output and human review | Not yet evaluated | Phase 5 |

No instructor sign-off, real client transcript or remote CI evidence implied.
