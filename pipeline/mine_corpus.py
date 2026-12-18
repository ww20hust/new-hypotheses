#!/usr/bin/env python3
"""Mine the TF-IDF corpus into per-chapter seed briefs:
  data/plan/<slug>.seed.json : ranked seed papers (chapter-relevant, across journals/years) + cross-field bridge papers
  data/plan/_overview.md     : corpus stats and per-chapter counts
Also writes dedupe ledger skeleton data/plan/_ledger.json
"""
import os, sys, json, pickle, re, time
import numpy as np
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapters import all_chapters, FIELDS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
PLAN = os.path.join(D, 'plan')

def main():
    recs = [json.loads(l) for l in open(os.path.join(D, 'corpus_all.jsonl'), encoding='utf-8')]
    X = sp.load_npz(os.path.join(D, 'corpus_tfidf.npz')).tocsr()
    vec = pickle.load(open(os.path.join(D, 'corpus_vec.pkl'), 'rb'))
    years = np.array([int(r['year'] or 0) for r in recs])
    codes = np.array([r['ref'][0] for r in recs])
    is_classic = (codes == 'K') | (codes == 'L')
    chs = all_chapters()
    os.makedirs(PLAN, exist_ok=True)
    # precompute field masks
    fcodes = {f[0]: set(f[4]) for f in FIELDS}
    # For chapter: score = max over subqueries of cosine sim; plus centroid similarity of top-300
    ledger = {}
    for ci, ch in enumerate(chs):
        subs = [s.strip() for s in ch['query'].split(',') if s.strip()]
        Q = vec.transform(subs)  # (k, V)
        sims = (X @ Q.T).toarray()  # (N, k)
        best = sims.max(axis=1)
        bestq = sims.argmax(axis=1)
        # exclude classics (treated separately), exclude review prefix R
        NONRES = {'News','Editorial','Comment','Interview','Portrait','Video-Audio Media','Published Erratum','Introductory Journal Article','Historical Article','Case Reports','Letter'}
        nonres = np.array([bool(NONRES & set(r.get('ptypes') or [])) for r in recs])
        ok = (codes != 'K') & (codes != 'L') & (~nonres)
        # relevance-tiered selection: top by best score, but enforce journal diversity
        order = np.argsort(-np.where(ok, best, -1))
        picked = []; per_j = {}
        for i in order:
            if best[i] < 0.045: break
            j = recs[i]['journal']; y = recs[i]['year']
            if per_j.get(j, 0) >= max(14, int(0.10 * 120)): continue
            if per_j.get((j, y), 0) >= 8: continue
            picked.append(int(i)); per_j[j] = per_j.get(j, 0) + 1; per_j[(j, y)] = per_j.get((j, y), 0) + 1
            if len(picked) >= 95: break
        # centroid expansion: top-250 papers -> centroid -> nearest papers from other fields (bridges)
        top = order[:250]
        cen = np.asarray(X[top].mean(axis=0))
        cen = sp.csr_matrix(cen)
        cs = (X @ cen.T).toarray().ravel()
        other = np.array([codes[i] not in fcodes[ch['field']] for i in range(len(recs))]) & ok & ~np.isin(np.arange(len(recs)), picked)
        cs_other = np.where(other, cs, -1)
        bridge_idx = []
        b_per_j = {}
        for i in np.argsort(-cs_other):
            if cs_other[i] <= 0: break
            j = recs[i]['journal']
            if b_per_j.get(j, 0) >= 4: continue
            bridge_idx.append(int(i)); b_per_j[j] = b_per_j.get(j, 0) + 1
            if len(bridge_idx) >= 26: break
        # classic hits
        cs_classic = np.where(is_classic, best, -1)
        classic_idx = [int(i) for i in np.argsort(-cs_classic)[:8] if cs_classic[i] > 0.03]
        def pack(i, score, tag):
            r = recs[i]
            return {'ref': r['ref'], 'year': r['year'], 'journal': r['journal'], 'title': r['title'],
                    'authors': r['authors'][:3], 'doi': r['doi'], 'score': round(float(score), 3), 'tag': tag,
                    'abstract': r.get('abstract', '')[:700], 'len': len(r.get('abstract', ''))}
        seed = {'chapter': ch['slug'], 'title': ch['title'], 'field': ch['field'], 'field_title': ch['field_title'],
                'subqueries': subs,
                'papers': [pack(i, best[i], 'core:' + subs[bestq[i]]) for i in picked],
                'bridges': [pack(i, cs[i], 'bridge') for i in bridge_idx],
                'classics': [pack(i, best[i], 'classic') for i in classic_idx]}
        json.dump(seed, open(os.path.join(PLAN, ch['slug'] + '.seed.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        ledger[ch['slug']] = {'field': ch['field'], 'prefix': ch['prefix'], 'n_seed': len(picked), 'n_bridge': len(bridge_idx), 'n_classic': len(classic_idx)}
        print(f"{ci+1:2d} {ch['slug']:42s} seed={len(picked):3d} bridge={len(bridge_idx):2d} classic={len(classic_idx)} top={best[order[0]]:.3f}")
    json.dump(ledger, open(os.path.join(PLAN, '_ledger.json'), 'w'), indent=1)
    # overview
    from collections import Counter
    cj = Counter(r['journal'] for r in recs); cy = Counter(r['year'] for r in recs); cc = Counter(r['ref'][0] for r in recs)
    with open(os.path.join(PLAN, '_overview.md'), 'w', encoding='utf-8') as f:
        f.write('# Corpus overview\n\n')
        f.write(f'Total unique records: {len(recs)} across {len(cj)} journals, years {min(cy)}-{max(cy)}.\n\n')
        f.write('Year counts: ' + ', '.join(f'{k}:{v}' for k, v in sorted(cy.items())) + '\n\n')
        f.write('Code counts (ref prefix): ' + ', '.join(f'{k}:{v}' for k, v in sorted(cc.items())) + '\n\n')
        f.write('Fields:\n' + '\n'.join(f'- {a} (codes {",".join(e)})' for a, b, c, d, e in FIELDS) + '\n\n')
        f.write('Journals:\n' + '\n'.join(f'- {k}: {v}' for k, v in sorted(cj.items(), key=lambda x: -x[1])) + '\n')
        f.write('\nChapters:\n' + '\n'.join(f'- {k}: {v["n_seed"]} seed, {v["n_bridge"]} bridge, {v["n_classic"]} classic' for k, v in ledger.items()) + '\n')

if __name__ == '__main__':
    main()
