#!/usr/bin/env python3
"""Reconcile data/plan/_batches.json with ground truth: done = output file exists; launched = a running (unfinished) writer agent's description names that (slug, batch)."""
import json, os, glob, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = '/Users/bdba/.claude/projects/-Users-bdba-Desktop-cursor-project-ww-1218-claude-----------------/75451238-00d6-40f1-b4e7-56893d446f16/subagents'
p = os.path.join(ROOT, 'data', 'plan', '_batches.json'); st = json.load(open(p))
inflight = set()
for mp in glob.glob(D + '/*.meta.json'):
    try: m = json.load(open(mp))
    except Exception: continue
    if m.get('finished'): continue
    if not str(m.get('name', '')).startswith('w'): continue
    m2 = re.match(r'(?:BIO|MOL|BRN|PLN|MAT) (\S+) b(\d+)$', m.get('description', ''))
    if m2:
        d, b = m2.group(1), int(m2.group(2))
        for r0 in st:
            if (r0["slug"] == d or r0["slug"].startswith("sensation-perception") and d == "sensation-perception") or (len(d) >= 8 and r0["slug"].startswith(d)): inflight.add((r0['slug'], b))
for r in st:
    r['batch'] = int(r['batch']); r['n'] = int(r['n'])
    r['done'] = os.path.exists(os.path.join(ROOT, r['out']))
    r['launched'] = (r['slug'], r['batch']) in inflight and not r['done']
json.dump(st, open(p, 'w'), indent=0)
print('done', sum(r['done'] for r in st), 'inflight', sum(r['launched'] for r in st), 'remaining', sum(1 for r in st if not r['done'] and not r['launched']), 'total', len(st))
