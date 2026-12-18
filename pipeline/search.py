#!/usr/bin/env python3
"""Search the harvested corpus by TF-IDF cosine similarity.

Usage:
  python3 pipeline/search.py "query text" [--n 20] [--journal nature,science] [--code X,M] [--year 2021-2026]
                                       [--chars 400] [--classic] [--full] [--title-only] [--list-refs f1,f2,...]
Options:
  --n N          number of hits (default 15)
  --journal J    comma list of journal slugs (e.g. nature,cell,nejm,lancet,jama)
  --code C       comma list of field-hint codes: X flood, M molecular-cell, G genomics, N neuro, I immuno,
                 U micro, C clinical, B metabolism, P chem/materials/physics, E eco/evo/plant, T methods/biotech/ai, H cognition, R review, K classics
  --year A-B     year range filter
  --chars N      abstract snippet length (default 380)
  --full         print the full abstract
  --classic      only classics (pre-2021)
  --exclude-refs a,b,c  drop these ref ids from results
  --random-sample K  ignore query and show K random papers (with filters)
Output: one block per hit: [ref] year | journal | title  \n   abstract snippet
"""
import sys, json, os, pickle, re, argparse
import numpy as np
import scipy.sparse as sp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
_cache = {}
def load():
    if _cache: return _cache
    import pickle as _p
    lm = _p.load(open(os.path.join(D, 'light_meta.pkl'), 'rb'))
    recs = lm['meta']; offs = lm['offs']
    X = sp.load_npz(os.path.join(D, 'corpus_tfidf.npz'))
    with open(os.path.join(D, 'corpus_vec.pkl'), 'rb') as f: vec = _p.load(f)
    blob = open(os.path.join(D, 'light_abs.bin'), 'rb')
    _cache.update(recs=recs, X=X, vec=vec, blob=blob, offs=offs, byref={r['ref']: i for i, r in enumerate(recs)})
    return _cache
def abstract_of(c, i):
    o, n = c['offs'][i]
    if not n: return ''
    c['blob'].seek(o); return c['blob'].read(n).decode('utf-8', 'replace')

SLUG_ALIASES = {'nat commun': 'nat-commun', 'nat-commun': 'nat-commun', 'sci adv': 'sci-adv', 'cell rep': 'cell-reports',
                'nat med': 'nat-medicine', 'nat med': 'nat-medicine', 'nat genet': 'nat-genetics', 'nat biotechnol': 'nat-biotechnol',
                'nat methods': 'nat-methods', 'nat cell biol': 'nat-cell-biol', 'mol cell': 'mol-cell', 'nat immunol': 'nat-immunol',
                'nat microbiol': 'nat-microbiol', 'cell host microbe': 'cell-host-microbe', 'cell metab': 'cell-metab', 'nat metab': 'nat-metab',
                'nat neurosci': 'nat-neurosci', 'nat ecol evol': 'nat-ecol-evol', 'nat plants': 'nat-plants', 'nat chem': 'nat-chem',
                'nat mater': 'nat-materials', 'nat nanotechnol': 'nat-nanotech', 'nat phys': 'nat-physics', 'nat hum behav': 'nat-hum-behav',
                'sci transl med': 'sci-transl-med', 'sci immunol': 'sci-immunol', 'sci signal': 'sci-signal', 'sci robot': 'sci-robot',
                'dev cell': 'dev-cell', 'cell stem cell': 'cell-stem-cell', 'cell chem biol': 'cell-chem-biol', 'nat chem biol': 'nat-chem-biol',
                'nat struct mol biol': 'nat-struct-mol-biol', 'nat cancer': 'nat-cancer', 'nat aging': 'nat-aging', 'nat biomed eng': 'nat-biomed-eng',
                'cancer cell': 'cancer-cell', 'cell genom': 'cell-genomics', 'cell syst': 'cell-systems', 'nat mach intell': 'nat-mach-intell',
                'curr biol': 'current-biology', 'lancet oncol': 'lancet-oncol', 'jama oncol': 'jama-oncol', 'jama intern med': 'jama-intern-med',
                'lancet infect dis': 'lancet-infect', 'n engl j med': 'nejm', 'jama': 'jama', 'lancet': 'lancet', 'med': 'med', 'nature': 'nature', 'science': 'science', 'cell': 'cell'}

def try_daemon(a, q):
    import socket
    sock = '/tmp/hyp_searchd.sock'
    if not os.path.exists(sock): return False
    req = {'query': q, 'n': a.n, 'journal': a.journal, 'code': a.code, 'year': a.year, 'exclude_refs': a.exclude_refs, 'classic': a.classic}
    if a.list_refs: req = {'cmd': 'list_refs', 'refs': [x.strip() for x in a.list_refs.split(',') if x.strip()]}
    try:
        s_ = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s_.settimeout(60); s_.connect(sock)
        s_.sendall((json.dumps(req) + '\n').encode('utf-8'))
        buf = b''
        while not buf.endswith(b'\n'):
            ch = s_.recv(1 << 20)
            if not ch: break
            buf += ch
        s_.close()
        resp = json.loads(buf.decode('utf-8'))
        if 'error' in resp: return False
    except Exception:
        return False
    if a.list_refs:
        for h in resp['hits']:
            if h.get('missing'): print(f"[missing {h['ref']}]"); continue
            ab = h['abstract']
            print(f"[{h['ref']}] {h['year']} | {h['journal']} | {h['title']}\n   {(ab if a.full else ab[:a.chars] + ('…' if len(ab) > a.chars else ''))}\n   authors: {', '.join(h['authors'])} | doi:{h['doi']} pmid:{h['pmid']}")
        return True
    for h in resp['hits']:
        ab = h['abstract']
        snip = ab if (a.full or a.title_only) else (ab[:a.chars] + ('…' if len(ab) > a.chars else ''))
        sc = f" score={h['score']:.3f}" if h.get('score') is not None else ''
        print(f"[{h['ref']}] {h['year']} | {h['journal']} | {h['title']}{sc}")
        if snip: print('   ' + snip.replace('\n', ' '))
    print(f"-- {len(resp['hits'])} shown of {resp['total']} matching papers")
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('query', nargs='*')
    ap.add_argument('--n', type=int, default=15)
    ap.add_argument('--journal', default='')
    ap.add_argument('--code', default='')
    ap.add_argument('--year', default='')
    ap.add_argument('--chars', type=int, default=380)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--title-only', action='store_true')
    ap.add_argument('--classic', action='store_true')
    ap.add_argument('--exclude-refs', default='')
    ap.add_argument('--list-refs', default='')
    a = ap.parse_args()
    q = ' '.join(a.query).strip()
    if try_daemon(a, q): return
    c = load(); recs, X, vec, byref = c['recs'], c['X'], c['vec'], c['byref']
    if a.list_refs:
        for rid in a.list_refs.split(','):
            rid = rid.strip()
            if rid not in byref: print(f'[missing {rid}]'); continue
            i = byref[rid]; r = recs[i]
            ab = abstract_of(c, i)
            print(f"[{r['ref']}] {r['year']} | {r['journal']} | {r['title']}\n   {ab if a.full else ab[:a.chars]}{'' if a.full or len(ab)<=a.chars else '…'}\n   authors: {', '.join(r.get('authors',[])[:4])} | doi:{r['doi']} pmid:{r['pmid']}")
        return
    q = ' '.join(a.query).strip()
    mask = np.ones(len(recs), dtype=bool)
    yrs = [int(recs[i]['year']) for i in range(len(recs))] if False else None
    if a.journal:
        js = set()
        for j in a.journal.split(','):
            j = j.strip().lower(); js.add(SLUG_ALIASES.get(j, j))
        mask &= np.array([r['slug'] in js for r in recs])
    if a.code:
        cs = set(x.strip().upper() for x in a.code.split(','))
        mask &= np.array([r['ref'][0] in cs for r in recs])
    if a.year:
        lo, _, hi = a.year.partition('-'); lo = int(lo); hi = int(hi or lo)
        mask &= np.array([lo <= int(r['year'] or 0) <= hi for r in recs])
    if a.classic:
        mask &= np.array([r['ref'][0] == 'K' for r in recs])
    excl = set(x.strip() for x in a.exclude_refs.split(',') if x.strip())
    if excl:
        mask &= np.array([r['ref'] not in excl for r in recs])
    idx_all = np.where(mask)[0]
    if len(idx_all) == 0:
        print('no records match filters'); return
    if q:
        qv = vec.transform([q])
        sims = (X[idx_all] @ qv.T).toarray().ravel()
        NONRES = {'News','Editorial','Comment','Interview','Portrait','Video-Audio Media','Published Erratum','Introductory Journal Article','Historical Article','Case Reports','Letter'}
        for k_, i_ in enumerate(idx_all):
            if NONRES & set(recs[i_].get('ptypes') or []): sims[k_] *= 0.45
        order = idx_all[np.argsort(-sims)][:a.n]
        scores = np.sort(sims)[::-1][:a.n]
    else:
        order = idx_all[:a.n]; scores = None
    for k, i in enumerate(order):
        r = recs[i]
        ab = abstract_of(c, i)
        snip = ab if (a.full or a.title_only) else (ab[:a.chars] + ('…' if len(ab) > a.chars else ''))
        sc = f' score={scores[k]:.3f}' if scores is not None else ''
        print(f"[{r['ref']}] {r['year']} | {r['journal']} | {r['title']}{sc}")
        if snip: print('   ' + snip.replace('\n', ' '))
    print(f"-- {len(order)} shown of {len(idx_all)} matching papers")

if __name__ == '__main__':
    main()
