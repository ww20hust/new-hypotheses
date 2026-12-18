#!/usr/bin/env python3
"""Batch queue manager for rolling subagent launches.
Usage:
  python3 pipeline/queue.py next N        -> print next N unlaunched, undone tasks (marks them launched)
  python3 pipeline/queue.py done OUT      -> mark output file done
  python3 pipeline/queue.py sync          -> mark launched tasks whose output exists as done
  python3 pipeline/queue.py status
"""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QP = os.path.join(ROOT, 'data', 'plan', '_batches.json')
st = json.load(open(QP))
def save(): json.dump(st, open(QP, 'w'), indent=0)
def sync():
    for r in st:
        if r.get('launched') and not r.get('done') and os.path.exists(os.path.join(ROOT, r['out'])): r['done'] = True
    save()
if len(sys.argv) < 2:
    print('usage'); sys.exit(1)
cmd = sys.argv[1]
if cmd == 'next':
    sync(); n = int(sys.argv[2]) if len(sys.argv) > 2 else 1; out = []
    for r in st:
        if r['done'] or r.get('launched'): continue
        r['launched'] = True; out.append(r)
        if len(out) >= n: break
    save()
    for r in out: print(f"{r['prefix']}|{r['slug']}|{r['batch']}|{r['n']}|{r['ids']}|{r['out']}|{r['field_title']}")
elif cmd == 'done':
    sync(); print('synced')
elif cmd == 'sync':
    sync()
elif cmd == 'status':
    sync(); d = sum(r['done'] for r in st); l = sum(bool(r.get('launched')) and not r['done'] for r in st)
    print(f"done {d} launched-inflight {l} remaining {len(st) - d - l} total {len(st)}")
    from collections import Counter
    c = Counter(r['field'] for r in st if r['done']); print('done by field', dict(c))
