#!/usr/bin/env python3
"""If a writer slot is free (< MAXRUN writer agents currently running) and batches remain, atomically claim the next batch and print its prompt.
Exit codes: 0 = prompt printed on stdout; 3 = no slot (print WAIT); 4 = queue empty (print QUEUE_EMPTY).
Environment: HYP_MAXRUN (default 19; the dispatcher itself occupies one of the 20 subagent slots).
"""
import os, json, glob, time, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = '/Users/bdba/.claude/projects/-Users-bdba-Desktop-cursor-project-ww-1218-claude-----------------/75451238-00d6-40f1-b4e7-56893d446f16/subagents'
MAXRUN = int(os.environ.get('HYP_MAXRUN', '19'))
META = json.load(open(os.path.join(ROOT, 'data', 'plan', '_meta.json'))) if os.path.exists(os.path.join(ROOT, 'data', 'plan', '_meta.json')) else {}
def running():
    n = 0
    for mp in glob.glob(D + '/*.meta.json'):
        try: m = json.load(open(mp))
        except Exception: continue
        if m.get('finished'): continue
        if META.get('dir') and not mp.startswith(META['dir']): continue
        tp = mp[:-10] + '.jsonl'
        # skip agents that never started (no transcript yet)
        if not os.path.exists(tp): continue
        # dead if no activity for > 25 min AND no output? keep simple: count
        n += 1
    return n
r = running()
if r >= MAXRUN:
    print('WAIT', r); sys.exit(3)
rc = os.system(f'python3 {os.path.join(ROOT, "pipeline", "take.py")} > /tmp/hyp_next_prompt.txt 2>/tmp/hyp_next_prompt.err')
txt = open('/tmp/hyp_next_prompt.txt').read()
if 'QUEUE_EMPTY' in txt: print('QUEUE_EMPTY'); sys.exit(4)
if not txt.strip(): print('WAIT', r); sys.exit(3)
print(txt.rstrip())
