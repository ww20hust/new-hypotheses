#!/usr/bin/env python3
"""Near-duplicate audit across all hypotheses.
Writes data/plan/_dedupe.json: [{'score', 'a', 'b', 'file_a', 'file_b', 'title_a', 'title_b', 'why'}] for pairs that look like the same hypothesis
(cosine on title+conjecture+card_short >= 0.30 bigram OR >= 0.45 unigram, or >=0.40 on title alone). --apply drops pairs already resolved (ids missing or marked)."""
import json, glob, os, sys, re, collections
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
hs = []
for f in sorted(glob.glob(os.path.join(ROOT, 'hypotheses', '*', '*.json'))):
    for h in json.load(open(f))['hypotheses']:
        h['_f'] = os.path.relpath(f, ROOT); hs.append(h)
ids = [h['id'] for h in hs]
def sims(texts, ng, minv):
    vec = TfidfVectorizer(stop_words='english', ngram_range=ng, sublinear_tf=True, max_features=80000)
    X = vec.fit_transform(texts); S = (X @ X.T).toarray(); np.fill_diagonal(S, 0)
    out = {}
    for i, j in zip(*np.where(S >= minv)):
        if i < j: out[(i, j)] = float(S[i, j])
    return out
full = sims([h['title'] + ' ' + h['conjecture'] + ' ' + h['card_short'] for h in hs], (1, 2), 0.30)
uni = sims([h['title'] + ' ' + h['conjecture'] + ' ' + h['card_short'] for h in hs], (1, 1), 0.45)
tit = sims([h['title'] for h in hs], (1, 2), 0.40)
pairs = {}
for d, why in ((full, 'content-bigram'), (uni, 'content-unigram'), (tit, 'title-bigram')):
    for (i, j), s in d.items():
        if (i, j) not in pairs or s > pairs[(i, j)]['score']:
            pairs[(i, j)] = {'score': round(s, 3), 'a': ids[i], 'b': ids[j], 'file_a': hs[i]['_f'], 'file_b': hs[j]['_f'], 'title_a': hs[i]['title'], 'title_b': hs[j]['title'], 'why': why}
out = sorted(pairs.values(), key=lambda x: -x['score'])
json.dump(out, open(os.path.join(ROOT, 'data', 'plan', '_dedupe.json'), 'w'), indent=1)
json.dump({'n': len(hs), 'fp': {h['id']: __import__('hashlib').md5((h['title'] + h['conjecture']).encode()).hexdigest() for h in hs}}, open(os.path.join(ROOT, 'data', 'plan', '_dedupe_fp.json'), 'w'))
print(f'{len(hs)} hypotheses, {len(out)} candidate duplicate pairs')
for p in out[:30]:
    print(f"{p['score']:.2f} [{p['why']}] {p['a']} ~ {p['b']}\n   {p['title_a']}\n   {p['title_b']}")
if '--words' in sys.argv:
    bych = collections.defaultdict(list)
    for h in hs: bych[h['id'].rsplit('-', 1)[0]].append(h)
    for ch, items in sorted(bych.items()):
        wc = collections.Counter()
        for h in items:
            wc.update(set(w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-]+", h['title']) if len(w) > 4))
        rep = [(w, c) for w, c in wc.most_common(6) if c >= max(5, len(items) // 5)]
        if rep: print(ch, rep)
