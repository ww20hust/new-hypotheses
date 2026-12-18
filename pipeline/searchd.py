#!/usr/bin/env python3
"""Tiny UNIX-socket search daemon: keeps TF-IDF index in memory; search.py falls back to local if absent."""
import os, sys, socket, json, pickle, argparse, threading
import numpy as np, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
SOCK = '/tmp/hyp_searchd.sock'
NONRES = {'News','Editorial','Comment','Interview','Portrait','Video-Audio Media','Published Erratum','Introductory Journal Article','Historical Article','Case Reports','Letter'}

def load():
    lm = pickle.load(open(os.path.join(D, 'light_meta.pkl'), 'rb'))
    recs = lm['meta']; offs = lm['offs']
    X = sp.load_npz(os.path.join(D, 'corpus_tfidf.npz')).tocsr()
    vec = pickle.load(open(os.path.join(D, 'corpus_vec.pkl'), 'rb'))
    blob = open(os.path.join(D, 'light_abs.bin'), 'rb')
    return recs, offs, X, vec, blob

def main():
    recs, offs, X, vec, blob = load()
    n = len(recs)
    byref = {r['ref']: i for i, r in enumerate(recs)}
    years = np.array([int(r['year'] or 0) for r in recs])
    codes = np.array([r['ref'][0] for r in recs])
    slugs = np.array([r['slug'] for r in recs])
    nonres = np.array([bool(NONRES & set(r.get('ptypes') or [])) for r in recs])
    lock = threading.Lock()
    def abstract_of(i):
        o, l = offs[i]
        if not l: return ''
        with lock:
            blob.seek(o); return blob.read(l).decode('utf-8', 'replace')
    if os.path.exists(SOCK): os.unlink(SOCK)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); srv.bind(SOCK); srv.listen(64)
    print('searchd ready', n, flush=True)
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from search import SLUG_ALIASES
    def handle(req):
        q = req.get('query', '')
        mask = np.ones(n, dtype=bool)
        if req.get('journal'):
            js = set(SLUG_ALIASES.get(j.strip().lower(), j.strip().lower()) for j in req['journal'].split(','))
            mask &= np.isin(slugs, list(js))
        if req.get('code'):
            cs = [c.strip().upper() for c in req['code'].split(',') if c.strip()]
            mask &= np.isin(codes, cs)
        if req.get('year'):
            lo, _, hi = req['year'].partition('-'); lo = int(lo); hi = int(hi or lo)
            mask &= (years >= lo) & (years <= hi)
        if req.get('classic'):
            mask &= np.isin(codes, ['K', 'L'])
        if req.get('exclude_refs'):
            ex = set(x.strip() for x in req['exclude_refs'].split(',') if x.strip())
            # map to indices (cheap enough)
            mask &= np.array([r['ref'] not in ex for r in recs])
        idx = np.where(mask)[0]
        out = []
        if len(idx) == 0: return {'hits': [], 'total': 0}
        if q:
            qv = vec.transform([q])
            sims = (X[idx] @ qv.T).toarray().ravel()
            sims = np.where(nonres[idx], sims * 0.45, sims)
            k = min(int(req.get('n', 15)), len(idx))
            part = np.argpartition(-sims, k - 1)[:k]
            part = part[np.argsort(-sims[part])]
            order = idx[part]; scores = sims[part]
        else:
            order = idx[:int(req.get('n', 15))]; scores = [None] * len(order)
        for i, s in zip(order, scores):
            r = recs[i]; ab = abstract_of(int(i))
            out.append({'ref': r['ref'], 'year': r['year'], 'journal': r['journal'], 'title': r['title'], 'score': (round(float(s), 3) if s is not None else None),
                        'abstract': ab, 'authors': r.get('authors', [])[:4], 'doi': r.get('doi', ''), 'pmid': r.get('pmid', ''), 'ptypes': r.get('ptypes', [])})
        return {'hits': out, 'total': int(len(idx))}
    while True:
        conn, _ = srv.accept()
        try:
            data = b''
            while not data.endswith(b'\n'):
                ch = conn.recv(65536)
                if not ch: break
                data += ch
            req = json.loads(data.decode('utf-8'))
            if req.get('cmd') == 'list_refs':
                hits = []
                for rid in req['refs']:
                    i = byref.get(rid)
                    if i is None: hits.append({'ref': rid, 'missing': True}); continue
                    r = recs[i]; hits.append({'ref': rid, 'year': r['year'], 'journal': r['journal'], 'title': r['title'], 'abstract': abstract_of(i), 'authors': r.get('authors', [])[:4], 'doi': r.get('doi', ''), 'pmid': r.get('pmid', ''), 'ptypes': r.get('ptypes', [])})
                resp = {'hits': hits, 'total': len(hits)}
            else:
                resp = handle(req)
            conn.sendall((json.dumps(resp, ensure_ascii=False) + '\n').encode('utf-8'))
        except Exception as e:
            try: conn.sendall((json.dumps({'error': str(e)}) + '\n').encode('utf-8'))
            except Exception: pass
        finally:
            conn.close()

if __name__ == '__main__':
    main()
