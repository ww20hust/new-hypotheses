#!/usr/bin/env python3
"""Build memory-lean search artifacts: data/light_meta.pkl (records without abstracts) + data/light_abs.bin (offsets)."""
import json, os, pickle, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
meta = []; offs = []; blob = open(os.path.join(D, 'light_abs.bin'), 'wb'); pos = 0
for l in open(os.path.join(D, 'corpus_all.jsonl'), encoding='utf-8'):
    r = json.loads(l)
    ab = r.pop('abstract', '') or ''
    meta.append(r)
    b = ab.encode('utf-8')
    offs.append((pos, len(b)))
    blob.write(b); pos += len(b)
blob.close()
pickle.dump({'meta': meta, 'offs': offs}, open(os.path.join(D, 'light_meta.pkl'), 'wb'))
print(len(meta), pos)
