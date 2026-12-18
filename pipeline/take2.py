#!/usr/bin/env python3
"""Claim the next unlaunched batch IF a writer slot is free. Running count is read from live subagent metadata (ground truth).
Prints prompt (exit 0), or 'WAIT n' (exit 3), or 'QUEUE_EMPTY' (exit 4)."""
import os, json, glob, re, fcntl, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = '/Users/bdba/.claude/projects/-Users-bdba-Desktop-cursor-project-ww-1218-claude-----------------/75451238-00d6-40f1-b4e7-56893d446f16/subagents'
MAXRUN = int(os.environ.get('HYP_MAXRUN', '19'))
def running():
    n = 0
    for mp in glob.glob(D + '/*.meta.json'):
        try: m = json.load(open(mp))
        except Exception: continue
        if m.get('finished'): continue
        if not str(m.get('name', '')).startswith('w'): continue
        if not os.path.exists(mp[:-10] + '.jsonl'): continue
        n += 1
    return n
r = running()
if r >= MAXRUN: print('WAIT', r); sys.exit(3)
QP = os.path.join(ROOT, 'data', 'plan', '_batches.json')
lock = open(os.path.join(ROOT, 'data', 'plan', '_queue.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
try:
    st = json.load(open(QP))
    for x in st:
        if x.get('launched') or x.get('done') or os.path.exists(os.path.join(ROOT, x['out'])): continue
        x['launched'] = True; x['claimed_at'] = __import__('time').strftime('%Y-%m-%d %H:%M:%S')
        json.dump(st, open(QP, 'w'), indent=0)
        line = f"{x['prefix']}|{x['slug']}|{x['batch']}|{x['n']}|{x['ids']}|{x['out']}|{x['field_title']}"
        print(subprocess.run(['bash', os.path.join(ROOT, 'pipeline', 'prompt.sh'), line], capture_output=True, text=True).stdout)
        sys.exit(0)
    print('QUEUE_EMPTY'); sys.exit(4)
finally:
    fcntl.flock(lock, fcntl.LOCK_UN)
