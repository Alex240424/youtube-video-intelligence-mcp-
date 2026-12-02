"""Offline documentation consistency gate; not a substitute for human review."""
import csv
import json
import re
from pathlib import Path
from datetime import date, datetime
from urllib.parse import urlparse
import yaml
from yt_mcp.tools.definitions import TOOL_DEFINITIONS

ROOT = Path(__file__).resolve().parents[1]


def main():
    docs = ROOT / 'docs'
    api = (docs / 'api.md').read_text(encoding='utf-8')
    sections = dict(re.findall(r'^### `([^`]+)`\n.*?```json\n(.*?)\n```', api, re.M | re.S))
    assert set(sections) == {d['name'] for d in TOOL_DEFINITIONS}
    for tool in TOOL_DEFINITIONS:
        assert json.loads(sections[tool['name']]) == tool['inputSchema'], tool['name']
    print('PASS nine documented schemas match canonical tool definitions')
    with (docs / 'traceability.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    ids = [r['requirement'] for r in rows]
    assert len(ids) == len(set(ids))
    required = {f'FR-{a}.{b}' for a, count in enumerate([6, 9, 5, 7, 7, 12]) for b in range(1, count+1)}
    required |= {f'SK-{a}.{b}' for a, count in enumerate([9,3,5],1) for b in range(1,count+1)}
    required |= {f'{prefix}-{i}' for prefix,count in [('CON',7),('IF',13),('DR',7),('TQ',8),('TR',7),('PR',11),('SB',6),('SE',7)] for i in range(1,count+1)}
    required |= {'TQ-SEC'}
    required |= {f'NFR-{family}-{i}' for family,count in [('SEC',5),('QUO',6),('REL',6),('MNT',2),('TST',2),('CMP',2),('USE',2),('DOC',1),('PERF',2),('SCAL',2),('AVAIL',1),('COMPAT',2),('ACC',2)] for i in range(1,count+1)}
    formal_ids = [rid for rid in ids if not rid.startswith('OPEN-')]
    open_ids = [rid for rid in ids if rid.startswith('OPEN-')]
    assert set(formal_ids) == required, (required-set(formal_ids),set(formal_ids)-required)
    expected_open_ids = {f'OPEN-{i}' for i in range(1, 13)}
    assert set(open_ids) == expected_open_ids, (expected_open_ids-set(open_ids), set(open_ids)-expected_open_ids)
    print(f'PASS {len(formal_ids)} formal requirement IDs and exactly {len(open_ids)} expected open tracking IDs')
    brain = ROOT / 'brain'
    notes = {p.stem for p in brain.rglob('*.md')}
    md = (docs / 'traceability.md').read_text(encoding='utf-8')
    for r in rows:
        assert r['brain_note'] in notes, r['requirement']
        assert f"| {r['requirement']} ({r['source_page']}) |" in md
        assert r['status_gap'].strip() and r['status_gap'].strip().lower() != 'pending', r['requirement']
    pending_counts = {'issue_url': 0, 'reviewed_pr_url': 0}
    for r in rows:
        for field, kind in (('issue_url', 'issues'), ('reviewed_pr_url', 'pull')):
            value = r[field].strip()
            if value.lower() == 'pending':
                pending_counts[field] += 1
                continue
            parsed = urlparse(value)
            expected_path = rf'/Alex240424/youtube-video-intelligence-mcp-/{kind}/\d+'
            assert parsed.scheme == 'https' and parsed.netloc == 'github.com', (r['requirement'], field, value)
            assert re.fullmatch(expected_path, parsed.path) and not parsed.query and not parsed.fragment, (r['requirement'], field, value)
    print(f'PASS {len(rows)} unique requirement IDs, Brain note references and non-empty status/gap descriptions')
    print(f"LINK AUDIT: issue URLs={len(rows)-pending_counts['issue_url']} valid-format, pending={pending_counts['issue_url']}; PR URLs={len(rows)-pending_counts['reviewed_pr_url']} valid-format, pending={pending_counts['reviewed_pr_url']}")
    print('NOTE: URL format validation does not verify remote existence, PR approval or review quality.')
    count = 0
    for area in ('resources','projects','areas'):
        for note in (brain / area).glob('*.md'):
            content = note.read_text(encoding='utf-8')
            assert content.startswith('---\n'), note
            data = yaml.safe_load(content.split('---',2)[1])
            assert isinstance(data,dict) and isinstance(data.get('title'),str) and data['title'].strip(), note
            assert isinstance(data.get('tags'),list) and data['tags'] and all(isinstance(x,str) and x.strip() for x in data['tags']), note
            if data.get('record_status') != 'historical-metadata-incomplete':
                assert isinstance(data.get('date'),(str,date,datetime)), note
                assert isinstance(data.get('authors'),list) and data['authors'] and all(isinstance(x,str) and x.strip() for x in data['authors']), note
            count += 1
    print(f'PASS {count} active Brain note frontmatter records (historical unknowns explicitly marked)')
    for skill in (ROOT/'skills').glob('*/SKILL.md'):
        links=set(re.findall(r'\[\[([a-zA-Z0-9_-]+)\]\]',skill.read_text(encoding='utf-8')))
        assert links & notes, skill
    for adr in (docs/'adr').glob('01[3-8]-canonical-*.md'):
        links=set(re.findall(r'\[\[([a-zA-Z0-9_-]+)\]\]',adr.read_text(encoding='utf-8')))
        assert links and links <= notes, adr
    print('PASS current ADRs and five skill citation targets')
    for path in (ROOT/'.github/workflows').glob('*.yml'):
        obj=yaml.load(path.read_text(encoding='utf-8'),Loader=yaml.BaseLoader)
        assert 'on' in obj and 'jobs' in obj, path
    print('PASS workflow YAML parses; remote GitHub Actions execution not verified')
    print('Phase 7 local documentation checks passed; human issue/PR/target/label/scope review remains pending.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
