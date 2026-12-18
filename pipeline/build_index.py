#!/usr/bin/env python3
"""Merge corpus jsonl into data/corpus_all.jsonl (with short ref ids) and build a TF-IDF search index.
Ref ids: prefix letter + 5 digits:
  X flagship multidisciplinary, M molecular-cell, G genomics, N neuro, I immuno, U micro, C clinical,
  B metabolism, P chem/materials/physics, E eco/evo/plant, T methods/biotech/ai, S signalling, H cognition/behaviour,
  R review, K classics (K = pre-2021 flagship classics; 'L' = classic reviews)
"""
import json, glob, os, pickle, re, sys, time
from sklearn.feature_extraction.text import TfidfVectorizer
import scipy.sparse as sp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
PREFIX = {'flagship': 'X', 'molecular-cell': 'M', 'genomics': 'G', 'neuro': 'N', 'immuno': 'I', 'micro': 'U',
          'clinical': 'C', 'metabolism': 'B', 'chem': 'P', 'materials': 'P', 'physics': 'P',
          'evolution-ecology': 'E', 'plant': 'E', 'methods': 'T', 'biotech': 'T', 'ai-methods': 'T', 'signalling': 'S', 'review': 'R', 'cognition-behaviour': 'H'}

def clean(t):
    t = re.sub(r'<[^>]+>', ' ', t or '')
    return re.sub(r'\s+', ' ', t).strip()

def main():
    recs = []
    seen_doi = set(); seen_t = set()
    jf = {}
    for line in open(os.path.join(ROOT, 'pipeline', 'harvest_pubmed.py'), encoding='utf-8'):
        m = re.match(r"\s*\('([a-z0-9\-]+)',\s*'([^']+)',\s*\d+,\s*'([a-z\-]+)'\)", line)
        if m: jf[m.group(1)] = (m.group(2), m.group(3))
    for path in sorted(glob.glob(os.path.join(D, 'corpus', '*.jsonl'))):
        slug = os.path.basename(path)[:-6]
        for line in open(path, encoding='utf-8'):
            try: r = json.loads(line)
            except Exception: continue
            ab = clean(r.get('abstract', '')); ti = clean(r.get('title', ''))
            if not ti: continue
            key = (r.get('doi') or '').lower() or ti.lower()[:80]
            if key in seen_doi or ti.lower()[:80] in seen_t: continue
            seen_doi.add(key); seen_t.add(ti.lower()[:80])
            fh = r.get('field_hint') or jf.get(slug, ('', 'flagship'))[1]
            recs.append({'ref': '', 'slug': slug, 'journal': jf.get(slug, (r.get('journal_abbr') or '', fh))[0], 'journal_full': r.get('journal', ''),
                         'year': r.get('year', ''), 'pmid': r.get('pmid', ''), 'doi': r.get('doi', ''), 'title': ti,
                         'authors': r.get('authors', []), 'ptypes': r.get('ptypes', []), 'field_hint': fh, 'abstract': ab})
    seen_p = set()
    for fn, pref, fh in (('classics.jsonl', 'K', 'classic'), ('classic_reviews.jsonl', 'L', 'classic-review')):
        cpath = os.path.join(D, fn)
        if not os.path.exists(cpath): continue
        for line in open(cpath, encoding='utf-8'):
            try: r = json.loads(line)
            except Exception: continue
            ab = clean(r.get('abstract', '')); ti = clean(r.get('title', ''))
            if not ti or len(ab) < 100: continue
            k = (r.get('doi') or '').lower() or ti.lower()[:80]
            if k in seen_p or k in seen_doi or ti.lower()[:80] in seen_t: continue
            seen_p.add(k); seen_doi.add(k); seen_t.add(ti.lower()[:80])
            recs.append({'ref': '', 'slug': 'classic', 'journal': r.get('venue', ''), 'journal_full': r.get('venue', ''),
                         'year': r.get('year', ''), 'pmid': r.get('pmid', ''), 'doi': r.get('doi', ''), 'title': ti,
                         'authors': r.get('authors', []), 'ptypes': [fh], 'field_hint': fh, 'citations': r.get('citations', 0), 'abstract': ab})
    counters = {}
    for r in recs:
        if r['field_hint'] == 'classic': p = 'K'
        elif r['field_hint'] == 'classic-review': p = 'L'
        else: p = PREFIX.get(r['field_hint'], 'X')
        counters[p] = counters.get(p, 0) + 1
        r['ref'] = f"{p}{counters[p]:05d}"
    with open(os.path.join(D, 'corpus_all.jsonl'), 'w', encoding='utf-8') as f:
        for r in recs: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('total records', len(recs), counters)
    t0 = time.time()
    docs = [r['title'] + '. ' + r['abstract'] for r in recs]
    vec = TfidfVectorizer(stop_words='english', ngram_range=(1, 2), min_df=2, max_df=0.6, sublinear_tf=True, strip_accents='unicode', token_pattern=r'(?u)\b[a-zA-Z][a-zA-Z\-]{1,}\b', max_features=400000)
    X = vec.fit_transform(docs)
    sp.save_npz(os.path.join(D, 'corpus_tfidf.npz'), X.astype('float32').tocsr())
    with open(os.path.join(D, 'corpus_vec.pkl'), 'wb') as f: pickle.dump(vec, f)
    print('index', X.shape, 'in', round(time.time() - t0, 1), 's')

if __name__ == '__main__':
    main()
