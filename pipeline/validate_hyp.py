#!/usr/bin/env python3
"""Validate hypothesis JSON files.
Usage: python3 pipeline/validate_hyp.py hypotheses/BIO/*.json ...
Checks: schema keys/types/lengths, ref ids exist in corpus, unique refs, inline [n] citations within range,
unique titles within file and across all files in the hypotheses dir, ids unique, no placeholder text.
Exit code 1 if any error.
"""
import sys, os, json, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, 'data', 'corpus_all.jsonl')
CORPUS_GZ = os.path.join(ROOT, 'data', 'corpus_refs.jsonl.gz')   # compact bibliographic-only copy committed to git (no abstracts)
_corpus = None
def corpus_refs():
    global _corpus
    if _corpus is None:
        _corpus = {}
        if os.path.exists(CORPUS):
            f = open(CORPUS, encoding='utf-8')
        else:
            import gzip
            f = gzip.open(CORPUS_GZ, 'rt', encoding='utf-8')
        with f:
            for l in f:
                r = json.loads(l); _corpus[r['ref']] = r
    return _corpus

REQ_STR = [('id', 6, 24), ('title', 12, 130), ('card_short', 4, 56), ('card_text', 60, 420),
           ('significance_if_true', 160, 1000), ('conjecture', 100, 600), ('summary', 420, 2400)]
CITE_RE = re.compile(r'\[(\d+(?:\s*[,–\-]\s*\d+)*)\]')
BAD_PHRASES = [r'lorem ipsum', r'\bplaceholder\b', r'\bTBD\b', r'\bTODO\b', r'\bXXX\b', r'as an AI\b', r'\bhypothetical hypothesis\b']

def cite_nums(text):
    out = []
    for m in CITE_RE.finditer(text or ''):
        body = m.group(1)
        for part in re.split(r'\s*,\s*', body):
            part = part.strip()
            mm = re.match(r'^(\d+)\s*[–\-]\s*(\d+)$', part)
            if mm:
                a, b = int(mm.group(1)), int(mm.group(2))
                if b - a > 20: continue
                out.extend(range(a, b + 1))
            elif part.isdigit(): out.append(int(part))
    return out

def check_hyp(h, ctx, errs, warns, seen_titles, seen_ids):
    hid = h.get('id', '?')
    def E(msg): errs.append(f'{ctx} [{hid}] {msg}')
    def W(msg): warns.append(f'{ctx} [{hid}] {msg}')
    if not isinstance(h, dict): E('not an object'); return
    for k, lo, hi in REQ_STR:
        v = h.get(k)
        if not isinstance(v, str) or not v.strip(): E(f'missing/empty {k}'); continue
        if len(v) < lo: E(f'{k} too short ({len(v)} < {lo})')
        if len(v) > hi: W(f'{k} long ({len(v)} > {hi})')
    if not re.match(r'^[A-Z]{3}-\d{2}-\d{2}$', h.get('id', '')): E('bad id format')
    if h.get('id') in seen_ids: E(f'duplicate id {h.get("id")}')
    seen_ids.add(h.get('id'))
    t = (h.get('title') or '').strip().lower()
    tk = re.sub(r'[^a-z0-9 ]', '', t)
    if tk in seen_titles: E(f'duplicate title: {h.get("title")}')
    seen_titles.add(tk)
    refs = h.get('refs')
    C = corpus_refs()
    if not isinstance(refs, list) or not (5 <= len(refs) <= 12): E(f'refs must be list of 5-12 (got {len(refs) if isinstance(refs, list) else type(refs)})')
    else:
        if len(set(refs)) != len(refs): E('duplicate refs in refs list')
        for r in refs:
            if r not in C: E(f'ref {r} not in corpus')
        # require at least 1 classic? optional; at least 2 years 2021+
        if all(r in C for r in refs):
            yrs = [int(C[r]['year'] or 0) for r in refs]
            if sum(1 for y in yrs if y >= 2021) < 3: W('fewer than 3 recent (2021+) refs')
            NONRES = {'News','Editorial','Comment','Interview','Portrait','Video-Audio Media','Published Erratum','Introductory Journal Article','Historical Article','Case Reports','Letter'}
            for r in refs:
                if NONRES & set(C[r].get('ptypes') or []): W(f'ref {r} is a non-research item ({C[r].get("ptypes")}): {C[r]["title"][:60]}')
                if any('retract' in str(x).lower() for x in (C[r].get('ptypes') or [])): W(f'ref {r} is a retracted publication: {C[r]["title"][:60]}')
            if sum(1 for r in refs if C[r]['ref'][0] in 'KL') == 0: W('no classic (K/L) ref')
    nref = len(refs) if isinstance(refs, list) else 0
    # citation numbering
    texts = [h.get('summary', '')]
    for k in ('significance_if_true', 'conjecture', 'card_text'): texts.append(h.get(k, ''))
    ev = h.get('evidence')
    if not isinstance(ev, list) or not (2 <= len(ev) <= 5): E('evidence must be list of 2-4 objects')
    else:
        for i, e in enumerate(ev):
            if not isinstance(e, dict): E(f'evidence[{i}] not object'); continue
            hd = e.get('heading', ''); tx = e.get('text', '')
            if not isinstance(hd, str) or not hd.strip(): E(f'evidence[{i}] missing heading')
            elif len(hd) > 72: W(f'evidence[{i}] heading long ({len(hd)})')
            if not isinstance(tx, str) or len(tx) < 150: E(f'evidence[{i}] text too short ({len(tx) if isinstance(tx,str) else 0})')
            elif len(tx) > 1400: W(f'evidence[{i}] text long ({len(tx)})')
            texts.append(tx)
    lim = h.get('limitations')
    if not isinstance(lim, list) or not (3 <= len(lim) <= 6): E('limitations must be list of 3-5 strings')
    else:
        for i, s in enumerate(lim):
            if not isinstance(s, str) or len(s) < 40: E(f'limitations[{i}] too short')
    fu = h.get('followups')
    if not isinstance(fu, list) or not (2 <= len(fu) <= 5): E('followups must be list of 2-4 strings')
    else:
        for i, s in enumerate(fu):
            if not isinstance(s, str) or len(s) < 30: E(f'followups[{i}] too short')
    ds = h.get('data_sources')
    if not isinstance(ds, list) or not (2 <= len(ds) <= 6): E('data_sources must be list of 2-5 strings')
    else:
        for i, s in enumerate(ds):
            if not isinstance(s, str) or len(s) < 12: E(f'data_sources[{i}] too short')
    if 'approach' in h and h['approach'] not in ('wet', 'dry', 'both'): E('approach invalid')
    if 'difficulty' in h and h['difficulty'] not in ('low', 'medium', 'high'): E('difficulty invalid')
    if 'topics' in h and not (isinstance(h['topics'], list) and 2 <= len(h['topics']) <= 8): W('topics should be 2-6 strings')
    if 'related' in h and not isinstance(h['related'], list): E('related not list')
    # citations
    alltext = ' '.join(texts)
    nums = cite_nums(alltext)
    if not nums: E('no inline [n] citations found')
    for n in nums:
        if n < 1 or n > nref: E(f'citation [{n}] out of range 1..{nref}'); break
    used = set(nums)
    if nref and used and max(used) < nref: W(f'ref(s) {sorted(set(range(1, nref + 1)) - used)} never cited')
    for b in BAD_PHRASES:
        if re.search(b, json.dumps(h), flags=re.I): E(f'placeholder phrase: {b}')
    # latin-only / too many emojis
    if re.search(r'[\U0001F300-\U0001FAFF]', json.dumps(h)): E('emoji found')

def main():
    files = []
    for a in sys.argv[1:]:
        files.extend(sorted(glob.glob(a)))
    if not files:
        files = sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '**', '*.json'), recursive=True))
    seen_titles = set(); seen_ids = set(); errs = []; warns = []; total = 0
    for f in files:
        ctx = os.path.relpath(f, ROOT)
        try: d = json.load(open(f, encoding='utf-8'))
        except Exception as e:
            errs.append(f'{ctx}: invalid JSON: {e}'); continue
        if isinstance(d, list): hs = d
        elif isinstance(d, dict):
            hs = d.get('hypotheses')
            if not isinstance(hs, list): errs.append(f'{ctx}: no "hypotheses" list'); continue
        else: errs.append(f'{ctx}: not object'); continue
        for h in hs:
            total += 1
            check_hyp(h, ctx, errs, warns, seen_titles, seen_ids)
    for w in warns[:60]: print('WARN', w)
    if len(warns) > 60: print(f'... {len(warns) - 60} more warnings')
    for e in errs[:120]: print('ERROR', e)
    if len(errs) > 120: print(f'... {len(errs) - 120} more errors')
    print(f'checked {total} hypotheses in {len(files)} files: {len(errs)} errors, {len(warns)} warnings')
    sys.exit(1 if errs else 0)

if __name__ == '__main__':
    main()
