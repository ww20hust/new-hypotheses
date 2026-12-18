#!/usr/bin/env python3
"""Print 'NAME|message' for running writer agents that have exceeded the tool-call threshold without writing output and were not nudged in the last 10 min."""
import json, glob, os, time, re, sys
D = '/Users/bdba/.claude/projects/-Users-bdba-Desktop-cursor-project-ww-1218-claude-----------------/75451238-00d6-40f1-b4e7-56893d446f16/subagents'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, 'data', 'plan', '_nudged.json')
state = json.load(open(STATE)) if os.path.exists(STATE) else {}
META = json.load(open(os.path.join(ROOT, 'data', 'plan', '_meta.json'))) if os.path.exists(os.path.join(ROOT, 'data', 'plan', '_meta.json')) else {}
thr = int(sys.argv[1]) if len(sys.argv) > 1 else 20
out = []
for mp in sorted(glob.glob(D + '/*.meta.json')):
    try: m = json.load(open(mp))
    except Exception: continue
    if m.get('finished'): continue
    name = m.get('name', '')
    if not name.startswith('w'): continue
    tp = mp[:-10] + '.jsonl'
    if not os.path.exists(tp): continue
    calls = 0; wrote_validate = 0; last_ts = os.path.getmtime(tp)
    for l in open(tp):
        try: r = json.loads(l)
        except Exception: continue
        msg = r.get('message', {})
        if isinstance(msg, dict) and isinstance(msg.get('content'), list):
            for b in msg['content']:
                if isinstance(b, dict) and b.get('type') == 'tool_use':
                    calls += 1
                    cmd = str((b.get('input', {}) or {}).get('command', '') or (b.get('input', {}) or {}).get('file_path', ''))
                    if 'validate_hyp.py' in cmd: wrote_validate += 1
    if calls >= thr and time.time() - state.get(name, 0) > 600 and time.time() - last_ts < 900:
        out.append(f"{name}|{'You have reached the tool-call budget. Stop searching or validating now: if your output file is not yet complete, write it now in ONE Bash heredoc (or Write) call; otherwise just finish and return your summary. Do not make further search calls.'}")
        state[name] = time.time()
json.dump(state, open(STATE, 'w'))
print('\n'.join(out))
