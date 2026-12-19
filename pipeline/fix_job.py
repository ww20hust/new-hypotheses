#!/usr/bin/env python3
"""Claim the next duplicate-rewrite fix job from data/plan/_fix_jobs.json and print its prompt.
Usage: fix_job.py [--list] [--show JOB]   Exit 0 prompt printed, 4 nothing pending.
State: data/plan/_fix_jobs_state.json {job: {claimed_at, status, fp_before}}"""
import json, os, sys, time, fcntl, glob, hashlib, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = os.path.join(ROOT, 'data', 'plan')
JOBS = os.environ.get('HYP_FIX_JOBS') or os.path.join(PL, '_fix_jobs.json')
STATE = os.environ.get('HYP_FIX_STATE') or os.path.join(PL, '_fix_jobs_state.json')

def load_all():
    H, F = {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))):
        for h in json.load(open(f))['hypotheses']:
            H[h['id']] = h; F[h['id']] = os.path.relpath(f, ROOT)
    return H, F

def fp(h):
    return hashlib.md5((h['title'] + h['conjecture']).encode()).hexdigest()

def cluster_titles(allH, h, drop):
    """titles of entries sharing tokens with h's title (to steer the fixer away)."""
    return []

if '--list' in sys.argv:
    jobs = json.load(open(JOBS))
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    for j in jobs:
        s = st.get(j['job'], {})
        print(j['job'], j['file'], [t['target'] for t in j['targets']], s.get('status', 'pending'))
    sys.exit(0)

lock = open((os.environ.get('HYP_FIX_STATE') or os.path.join(PL, '_fix_jobs_state.json')) + '.lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
try:
    jobs = json.load(open(JOBS))
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    H, F = load_all()
    if '--show' in sys.argv:  # noqa
        chosen = [j for j in jobs if j['job'] == sys.argv[sys.argv.index('--show') + 1]][0]
    else:
        chosen = None
        for j in jobs:
            s = st.get(j['job'], {})
            if s.get('status') == 'done' and s.get('fp_after') == {t['target']: fp(H[t['target']]) for t in j['targets']}: continue
            if s.get('status') == 'claimed' and time.time() - s.get('claimed_at', 0) < 3600: continue
            if s.get('status') == 'done': pass  # anchor changed -> consider again? skip to avoid thrash
            if s.get('status') == 'done': continue
            chosen = j; break
        if not chosen:
            print('FIX_JOBS_EMPTY'); sys.exit(4)
        st[chosen['job']] = {'status': 'claimed', 'claimed_at': time.time(),
                             'fp_before': {t['target']: fp(H[t['target']]) for t in chosen['targets']}}
        json.dump(st, open(STATE, 'w'), indent=1)

    # build prompt
    fb = chosen['file']
    slug = os.path.basename(fb)[:-5]
    brief = os.path.join('data', 'briefs', slug + '.md')
    pref = chosen['targets'][0]['target'].split('-')[0]
    nt = len(chosen['targets'])
    budget = 16 + 10 * nt
    out = []
    out.append(f'''You are a senior scientist acting as a strict editor for the "New Hypotheses from Everyday Unpadded Research" catalog. Project root: /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research — run everything from there. Job {chosen['job']}.

File to edit (the ONLY file you may modify): {fb}. Read it and the brief {brief} (schema and length limits; follow the brief's limits strictly). Other entries in the file must stay byte-for-byte identical; ONLY the entries named below are rewritten (id, position in the "hypotheses" list and all other fields untouched).

You must REWRITE {nt} entr{'y' if nt == 1 else 'ies'} into clearly DIFFERENT, equally important, specific and falsifiable hypotheses in the SAME chapter (same chapter scope and primary sub-topic angle as the brief). Each rewritten entry currently duplicates (barely reworded variant of) the "anchor" entry quoted below, which stays unchanged. Do not reword the duplicate: change the claim, the mechanism, the outcome and the tested population so no reader would call them the same idea. Do not simply invert or negate the anchor either — choose a genuinely different, important, currently uncovered hypothesis for this chapter.
''')
    for t in chosen['targets']:
        b = t['target']; A = H[b]
        out.append(f'''
==================== TARGET {b} — REWRITE ALL FIELDS ====================
Current title: {A['title']}
Current conjecture (the duplicate claim — must NOT survive in any form): {A['conjecture']}
Current refs: {A.get('refs')}
Current bridge: {A.get('bridge', '')}
''')
        for k in t['keep']:
            K = H[k]
            out.append(f'''ANCHOR {k} (in {F[k]} — LEAVE UNCHANGED; do not cite-merge with it):
  title: {K['title']}
  conjecture: {K['conjecture']}
''')
        # other neighbours: same-cluster ids to stay away from
        out.append(f'''Stay away from these neighbouring claims already present in the catalog: ''')
        out.append('; '.join(H[t2['target']]['title'] for t2 in chosen['targets'] if t2['target'] != b) or '(none)')
        out.append('\n')
    out.append(f'''
Steps (HARD BUDGET {budget} tool calls; batch queries in one Bash call with shell for-loops):
1. Read the file {fb} and the brief. List all titles of the chapter so you pick an uncovered angle:
   python3 -c "import json,glob; [print(h['id'],'|',h['title']) for f in sorted(glob.glob('hypotheses/{pref}/*.json')) for h in json.load(open(f))['hypotheses']]" | cut -c1-150
2. For each target, choose an important, currently uncovered hypothesis inside the chapter's scope and matching this batch's primary sub-topic (as stated in the brief; also fine if it stays inside the chapter theme). Use the fast search daemon: `python3 pipeline/search.py "query words" --n 8 --chars 450` (~0.1 s) and verify every ref in full with `python3 pipeline/search.py --list-refs ID1,ID2 --full`. Every ref must be a real corpus paper whose abstract you actually read, described accurately (no invented numbers); every ref cited inline as [n] in the summary; no News/Editorial/Comment refs.
3. Replace EVERY field of the target entry: title, card_short, card_text, significance_if_true, conjecture, summary (with inline [n] citations), evidence (2-4 {{heading,text}} strands), limitations (3-5), followups (2-4), data_sources (2-5), approach (wet|dry|both), difficulty (low|medium|high), topics (3-6), bridge (<=90 chars, optional but preferred), related (list of ids), refs (6-12 corpus ids in citation order). Follow the brief's length limits. Keep the JSON structure identical to the existing entry (same keys; optional keys may be kept).
4. Write the whole file back with ONE python heredoc (load the file, replace ONLY the dicts whose 'id' is in the target list, json.dump with ensure_ascii=False, indent=1), then run `python3 pipeline/validate_hyp.py {fb}` and fix every ERROR (exit code must be 0). Also check that entries you did not touch are identical.
5. Never edit any other file. Exit 0 when the validator is clean.
Return: for each target its id, new title, and the validator result.''')
    print('\n'.join(out))
finally:
    fcntl.flock(lock, fcntl.LOCK_UN)
