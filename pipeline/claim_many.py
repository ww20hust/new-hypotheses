#!/usr/bin/env python3
"""Block until at least one writer slot is free, then claim as many batches as there are free slots (max MAXC, default 6).
Writes claimed prompts to /tmp/hyp_claim_<k>.txt (one file per claimed batch, cleared first) and prints a one-line summary: 'CLAIMED n slug:batch ...' or QUEUE_EMPTY."""
import subprocess, time, sys, os, re, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAXC = int(sys.argv[1]) if len(sys.argv) > 1 else 6
for f in glob.glob('/tmp/hyp_claim_*.txt'): os.unlink(f)
summary = []
t0 = time.time()
while len(summary) < MAXC and time.time() - t0 < 1500:
    r = subprocess.run(['python3', os.path.join(ROOT, 'pipeline', 'take_if_slot.py')], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        k = len(summary)
        open(f'/tmp/hyp_claim_{k}.txt', 'w').write(r.stdout)
        m = re.search(r'data/briefs/([^\s]+)\.md', r.stdout)
        summary.append(m.group(1) if m else '?')
        print('CLAIMED', summary[-1], flush=True)
        continue
    if r.returncode == 4: break
    time.sleep(4)
print('DONE', len(summary))
