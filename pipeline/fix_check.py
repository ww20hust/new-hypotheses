#!/usr/bin/env python3
"""Mark claimed fix jobs 'done' when every target's (title+conjecture) fingerprint changed; print status."""
import json, os, glob, hashlib, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = os.path.join(ROOT, 'data', 'plan')
SP = os.environ.get('HYP_FIX_STATE') or os.path.join(PL, '_fix_jobs_state.json')
J = os.environ.get('HYP_FIX_JOBS') or os.path.join(PL, '_fix_jobs.json')
H = {}
for f in sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))):
    for h in json.load(open(f))['hypotheses']: H[h['id']] = h
def fp(h): return hashlib.md5((h['title'] + h['conjecture']).encode()).hexdigest()
st = json.load(open(SP)); jobs = {j['job']: j for j in json.load(open(J))}
for k, v in st.items():
    if v.get('status') != 'claimed': continue
    j = jobs[k]
    after = {t['target']: fp(H[t['target']]) for t in j['targets']}
    changed = [t for t in after if after[t] != v['fp_before'].get(t)]
    if len(changed) == len(j['targets']):
        v['status'] = 'done'; v['fp_after'] = after; v['done_at'] = time.time()
    elif changed:
        v['fp_after_partial'] = after
    print(k, v['status'], 'changed', len(changed), '/', len(j['targets']))
json.dump(st, open(SP, 'w'), indent=1)
print('pending:', [k for k, j in jobs.items() if st.get(k, {}).get('status') != 'done'])
