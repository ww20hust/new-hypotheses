#!/usr/bin/env python3
"""Summarize the harvested corpus: per-journal counts, years, field hints; write data/corpus_stats.json."""
import json, glob, os, collections, re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
stats={}; total=0
for p in sorted(glob.glob(os.path.join(ROOT,'data','corpus','*.jsonl'))):
    slug=os.path.basename(p)[:-6]
    rows=[json.loads(l) for l in open(p,encoding='utf-8')]
    yr=collections.Counter(r.get('year') for r in rows)
    stats[slug]={'n':len(rows),'years':dict(sorted(yr.items())),'field':rows[0].get('field_hint') if rows else '', 'journal':rows[0].get('journal') if rows else ''}
    total+=len(rows)
json.dump({'total':total,'journals':stats}, open(os.path.join(ROOT,'data','corpus_stats.json'),'w'), ensure_ascii=False, indent=1)
print('total records', total, 'journals', len(stats))
