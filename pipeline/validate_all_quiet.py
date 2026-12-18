#!/usr/bin/env python3
"""Validate all hypothesis files; print only files with errors (or a summary line)."""
import glob, subprocess, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []
for f in sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))):
    r = subprocess.run(['python3', os.path.join(ROOT, 'pipeline', 'validate_hyp.py'), f], capture_output=True, text=True)
    if r.returncode != 0:
        bad.append((os.path.relpath(f, ROOT), [l for l in r.stdout.splitlines() if l.startswith('ERROR')][:5]))
for f, errs in bad:
    print('BAD', f); [print('   ', e) for e in errs]
print('OK' if not bad else f'{len(bad)} bad', '| files', len(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))))
