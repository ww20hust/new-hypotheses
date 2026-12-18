#!/usr/bin/env python3
"""Report in-flight agents: name, finished?, tool calls, last event time, whether their output file exists."""
import json, glob, os, time, sys
D = '/Users/bdba/.claude/projects/-Users-bdba-Desktop-cursor-project-ww-1218-claude-----------------/75451238-00d6-40f1-b4e7-56893d446f16/subagents'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
st = json.load(open(os.path.join(ROOT, 'data', 'plan', '_batches.json')))
name2out = {}
for r in st:
    # name pattern: wX-YY from launch order unknown; map by description in meta
    pass
for mp in sorted(glob.glob(D + '/*.meta.json')):
    m = json.load(open(mp))
    name = m.get('name', '?'); desc = m.get('description', '')
    tp = mp[:-10] + '.jsonl'
    calls = 0; last_ts = 0; last_cmd = ''
    if os.path.exists(tp):
        last_ts = os.path.getmtime(tp)
        for l in open(tp):
            try: r = json.loads(l)
            except Exception: continue
            msg = r.get('message', {})
            if isinstance(msg, dict) and isinstance(msg.get('content'), list):
                for b in msg['content']:
                    if isinstance(b, dict) and b.get('type') == 'tool_use':
                        calls += 1; last_cmd = str((b.get('input', {}) or {}).get('command', '') or b.get('name'))[:70].replace('\n', ' ')
    print(f"{name:8s} {'FIN' if m.get('finished') else 'run'} tools={calls:3d} age={int(time.time() - last_ts):4d}s  {desc[:38]:38s} | {last_cmd}")
