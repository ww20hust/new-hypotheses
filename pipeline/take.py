#!/usr/bin/env python3
"""Atomically assign the next unlaunched, undone batch to a writer agent and print its prompt.
Usage: python3 pipeline/take.py
Prints QUEUE_EMPTY if nothing is left. Writes the assigned task to data/plan/_assigned.jsonl for the coordinator.
"""
import os, json, fcntl, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QP = os.path.join(ROOT, 'data', 'plan', '_batches.json')
lock = open(os.path.join(ROOT, 'data', 'plan', '_queue.lock'), 'w')
fcntl.flock(lock, fcntl.LOCK_EX)
try:
    st = json.load(open(QP))
    for r in st:
        if r.get('launched') or r.get('done'): continue
        if os.path.exists(os.path.join(ROOT, r['out'])): r['done'] = True; continue
        r['launched'] = True; r['claimed_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
        json.dump(st, open(QP, 'w'), indent=0)
        with open(os.path.join(ROOT, 'data', 'plan', '_assigned.jsonl'), 'a') as f:
            f.write(json.dumps({'prefix': r['prefix'], 'slug': r['slug'], 'batch': r['batch'], 'out': r['out'], 'at': r['claimed_at']}) + '\n')
        line = f"{r['prefix']}|{r['slug']}|{r['batch']}|{r['n']}|{r['ids']}|{r['out']}|{r['field_title']}"
        out = subprocess.run(['bash', os.path.join(ROOT, 'pipeline', 'prompt.sh'), line], capture_output=True, text=True).stdout
        print(out)
        break
    else:
        print('QUEUE_EMPTY')
finally:
    fcntl.flock(lock, fcntl.LOCK_UN)
