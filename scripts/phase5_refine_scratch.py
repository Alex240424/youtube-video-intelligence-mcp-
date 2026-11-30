"""Isolated duplicate/link-repair demonstration; never edits the production vault."""
from pathlib import Path
import tempfile, shutil, subprocess, sys
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as t:
    scratch=Path(t); shutil.copytree(root/'brain',scratch/'brain'); (scratch/'scripts').mkdir(); shutil.copy(root/'scripts/validate_brain.py',scratch/'scripts')
    b=scratch/'brain'; primary=b/'resources'/'playlist-approval-invariant.md'; duplicate=b/'inbox'/'approval-invariant-copy.md'
    duplicate.write_text('# Scratch duplicate of playlist-approval-invariant\n\nHash binds proposal content but cannot authorize writes. Source: src/yt_mcp/models/proposal.py.\n\nUnique scratch observation: approval rejection must not mutate the provider. [[playlist-aproval-invariant]]\n',encoding='utf8')
    validate=lambda: subprocess.run([sys.executable,str(scratch/'scripts/validate_brain.py')],capture_output=True,text=True,timeout=20)
    before=validate(); assert before.returncode!=0 and 'playlist-aproval-invariant' in before.stdout
    print('BEFORE: scratch validator rejected a deliberate broken link.')
    # Read both notes, identify same subject, retain new test observation and source; correct the unambiguous typo.
    old=primary.read_text(encoding='utf8'); dup=duplicate.read_text(encoding='utf8'); assert 'Hash binds proposal content' in dup
    assert 'proposal hash binds' in old
    primary.write_text(old+'\n## Scratch evaluation observation\nApproval rejection must not mutate the provider. Source: `tests/test_phase4_compliance.py`, CanonicalSkillTests.test_skill_deny_and_insufficient_budget. See [[hash-bound-proposals]].\n',encoding='utf8')
    duplicate.unlink()
    after=validate(); assert after.returncode==0 and '0 broken links' in after.stdout
    assert 'Approval rejection must not mutate the provider' in primary.read_text(encoding='utf8')
    assert not duplicate.exists()
    print('AFTER: merged duplicate into canonical note, retained unique observation and source, repaired link to canonical concept; scratch validator passed.')
    print('Scratch copy only; no synthetic defects or observations merged into production Brain.')
