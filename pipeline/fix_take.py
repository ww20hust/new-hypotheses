#!/usr/bin/env python3
"""Claim a duplicate pair to fix (rewrite entry B). Usage: fix_take.py [--min 0.45] [--all]
Reads data/plan/_dedupe.json + _dedupe_fp.json (written by audit_dedupe.py). State: data/plan/_fix_state.json
Exit 0 prompt printed; 4 nothing to fix."""
import json, os, sys, time, fcntl, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = os.path.join(ROOT, 'data', 'plan')
MIN = float(sys.argv[sys.argv.index('--min') + 1]) if '--min' in sys.argv else 0.45
lock = open(os.path.join(PL, '_fix.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
try:
    pairs = json.load(open(os.path.join(PL, '_dedupe.json')))
    fp = json.load(open(os.path.join(PL, '_dedupe_fp.json')))['fp']
    SP = os.path.join(PL, '_fix_state.json')
    state = json.load(open(SP)) if os.path.exists(SP) else {}
    chosen = None
    for p in pairs:
        if p['a'] not in fp or p['b'] not in fp: continue
        if p['score'] < MIN and p['why'] != 'title-bigram': continue
        k = p['a'] + '|' + p['b']
        s = state.get(k, {})
        if s.get('fp_b_after') == fp[p['b']]: continue          # b was rewritten -> resolved
        if s.get('tries', 0) >= 2: continue
        if s.get('claimed_at') and s.get('fp_b_at_claim') == fp[p['b']] and time.time() - s['claimed_at'] < 2400: continue  # in flight
        chosen = p; chosen['_k'] = k; break
    if not chosen:
        print('FIX_QUEUE_EMPTY'); sys.exit(4)
    k = chosen['_k']; s = state.get(k, {})
    s.update({'tries': s.get('tries', 0) + 1, 'claimed_at': time.time(), 'fp_b_at_claim': fp[chosen['b']], 'fp_a': fp[chosen['a']]})
    state[k] = s; json.dump(state, open(SP, 'w'), indent=0)
    def get(hid):
        for f in sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))):
            d = json.load(open(f))
            for h in d['hypotheses']:
                if h['id'] == hid: return os.path.relpath(f, ROOT), h
    fa, HA = get(chosen['a']); fb, HB = get(chosen['b'])
    pref = chosen['b'].split('-')[0]
    print(f'''You are a senior scientist acting as a strict editor for the "New Hypotheses from Everyday Unpadded Research" catalog. Project root: /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research — run everything from there.

Two entries state essentially the same hypothesis (similarity {chosen['score']:.2f}, {chosen['why']}). REWRITE entry {chosen['b']} in {fb} into a clearly DIFFERENT, equally important, specific and falsifiable hypothesis in the same chapter; leave {chosen['a']} untouched. Do not reword: change the claim, the outcome, the mechanism or the tested population so no reader would call the two the same idea. Stay inside this chapter's topic scope and on the same primary sub-topic if the brief names one for your batch (read data/briefs/{os.path.basename(fb)[:-5]}.md for schema and length limits).

DUPLICATE A — {chosen['a']} (LEAVE UNCHANGED):
  title: {HA['title']}
  conjecture: {HA['conjecture']}
  significance_if_true: {HA['significance_if_true'][:420]}
  topics: {HA.get('topics')}

TARGET TO REWRITE — {chosen['b']} (in {fb}):
  title: {HB['title']}
  conjecture: {HB['conjecture']}
  card_short: {HB.get('card_short','')}
  bridge: {HB.get('bridge','')}
  difficulty: {HB.get('difficulty')}
  refs: {HB.get('refs')}

Steps (HARD BUDGET 14 tool calls):
1. Read the file {fb} (your entry is the one with id {chosen['b']}) and the brief data/briefs/{os.path.basename(fb)[:-5]}.md. List the titles of all entries in the chapter: `python3 -c "import json,glob; [print(h['id'],'|',h['title']) for f in sorted(glob.glob('hypotheses/{pref}/*.json')) for h in json.load(open(f))['hypotheses']]"`.
2. Pick an uncovered, important angle in the chapter that fits this batch's primary sub-topic. Search with `python3 pipeline/search.py "query" --n 8 --chars 450 --full` (fast daemon, ~0.1 s per query; batch several queries per Bash call with a for-loop). Verify refs with `python3 pipeline/search.py --list-refs ID1,ID2 --full`.
3. Replace EVERY field of the {chosen['b']} entry (id stays {chosen['b']}): title, card_short, card_text, significance_if_true, conjecture, summary, evidence (2-4 strands), limitations (3-5), followups (2-4), data_sources (2-5), approach (wet|dry|both), difficulty (low|medium|high), topics (3-6), bridge (<=90 chars), related (list of ids), refs (6-12 real corpus ids, every one read and cited inline as [n]). Use the same JSON structure as the existing entry; keep the rest of the file unchanged (other hypotheses in the file must stay identical).
4. Write the whole file back with ONE python heredoc (load the file, replace the dict for {chosen['b']}, json.dump), then run `python3 pipeline/validate_hyp.py {fb}` and fix any ERROR. Exit 0. Never edit any other file.
Return: the new title and validator result.''')
finally:
    fcntl.flock(lock, fcntl.LOCK_UN)
