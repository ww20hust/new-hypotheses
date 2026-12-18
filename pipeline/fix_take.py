#!/usr/bin/env python3
"""Claim a duplicate pair to fix. Reads data/plan/_dedupe.json (from audit_dedupe.py), picks the highest-score unresolved pair, and prints a fixer prompt for the entry to REWRITE.
State: data/plan/_fix_state.json  {pair_key: {'tries': n, 'claimed_at': ..., 'done_fp': md5}}
Exit codes: 0 prompt printed; 4 nothing to fix."""
import json, os, sys, hashlib, time, fcntl
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PL = os.path.join(ROOT, 'data', 'plan')
lock = open(os.path.join(PL, '_fix.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
try:
    pairs = json.load(open(os.path.join(PL, '_dedupe.json')))
    fp = json.load(open(os.path.join(PL, '_dedupe_fp.json')))['fp']
    SP = os.path.join(PL, '_fix_state.json')
    state = json.load(open(SP)) if os.path.exists(SP) else {}
    # drop entries that no longer exist / whose pair is gone
    live = set()
    for p in pairs:
        if p['a'] not in fp or p['b'] not in fp: continue
        k = p['a'] + '|' + p['b']; live.add(k)
        if k in state and state[k].get('fp_b_after') == fp[p['b']]: continue  # fixed (b changed) -> resolved
        p['_k'] = k
        if p['score'] >= 0.42 or p['why'] == 'title-bigram':
            if state.get(k, {}).get('tries', 0) >= 3: continue
            if state.get(k, {}).get('claimed_at') and time.time() - state[k]['claimed_at'] < 3600 and state[k].get('fp_b_at_claim') == fp[p['b']]: continue  # in flight
            chosen = p
            break
    else:
        print('FIX_QUEUE_EMPTY'); sys.exit(4)
    k = chosen['_k']
    state[k] = {'tries': state.get(k, {}).get('tries', 0) + 1, 'claimed_at': time.time(), 'fp_b_at_claim': fp[chosen['b']], 'fp_a': fp[chosen['a']]}
    json.dump(state, open(SP, 'w'), indent=0)
    # load both entries
    def get(hid):
        for p in pairs: pass
        import glob
        for f in glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json')):
            d = json.load(open(f))
            for h in d['hypotheses']:
                if h['id'] == hid: return os.path.relpath(f, ROOT), h
    fa, HA = get(chosen['a']); fb, HB = get(chosen['b'])
    pref = chosen['b'].split('-')[0]
    prompt = f'''You are a senior scientist acting as a strict editor for the "New Hypotheses from Everyday Unpadded Research" catalog. Project root: /Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research — run everything from there.

Two entries in the catalog state essentially the same hypothesis (similarity {chosen['score']:.2f}, {chosen['why']}). Your job: REWRITE the entry {chosen['b']} (in {fb}) so that it becomes a clearly DIFFERENT, equally important, specific and falsifiable hypothesis in the same chapter, and leave the other entry ({chosen['a']}) untouched. Do not merely reword; change the claim, the outcome, the mechanism or the tested population so that a reader would not call the two the same idea. Stay inside this chapter's topic scope.

DUPLICATE A — {chosen['a']} (leave unchanged):
  title: {HA['title']}
  conjecture: {HA['conjecture']}
  card_short: {HA.get('card_short','')}
  significance_if_true: {HA['significance_if_true'][:400]}
  topics: {HA.get('topics')}

TARGET TO REWRITE — {chosen['b']} (in {fb}):
  title: {HB['title']}
  conjecture: {HB['conjecture']}
  card_short: {HB.get('card_short','')}
  bridge: {HB.get('bridge','')}
  refs: {HB.get('refs')}

Rules:
- Keep the id {chosen['b']} and the file path; replace every field of this one entry (title, card_short, card_text, significance_if_true, conjecture, summary, evidence, limitations, followups, data_sources, approach, difficulty, topics, bridge, related, refs) with the new hypothesis. You may reuse refs already listed in the target entry (their abstracts are in data/plan/_sources working corpus) or search for better ones.
- The catalog has ~{len(fp)} entries; before finalising, check the neighbouring entries of this chapter for overlap: run `python3 - <<'P'
import json,glob
for f in sorted(glob.glob('hypotheses/{pref}/*.json')):
    d=json.load(open(f))
    for h in d['hypotheses']:
        if h['id']!='{chosen['b']}': print(h['id'],'|',h['title'])
P` and pick an angle none of them already covers.
- HARD BUDGET: at most 14 tool calls. Read your entry in {fb} and the brief data/briefs/{os.path.basename(fb)[:-5]}.md (schema, length limits, workflow). Search with `python3 pipeline/search.py "query" --n 8 --chars 450 [--full]` and verify refs with `python3 pipeline/search.py --list-refs ID1,ID2 --full`. Every ref must be a real corpus paper whose abstract you read; every ref cited inline as [n]; 6–12 refs.
- Write the whole file back in ONE Bash heredoc (python json.dump) or Write call, then run `python3 pipeline/validate_hyp.py {fb}` and fix every ERROR. Exit with code 0.
- Never edit any other file. Do not start servers.
Return: the new title, the validator result.'''
    print(prompt)
finally:
    fcntl.flock(lock, fcntl.LOCK_UN)
