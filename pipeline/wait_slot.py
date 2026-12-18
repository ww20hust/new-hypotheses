#!/usr/bin/env python3
"""Block until a writer slot is free (using take_if_slot.py), claim one batch, and copy its prompt to /tmp/hyp_pending_prompt.txt."""
import subprocess, time, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
while True:
    r = subprocess.run(['python3', os.path.join(ROOT, 'pipeline', 'take_if_slot.py')], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        open('/tmp/hyp_pending_prompt.txt', 'w').write(r.stdout)
        import re
        m = re.search(r'data/briefs/[^\s]+\.md', r.stdout)
        print('CLAIMED', m.group(0) if m else '?'); sys.exit(0)
    if r.returncode == 4:
        print('QUEUE_EMPTY'); sys.exit(0)
    time.sleep(4)
