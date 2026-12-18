#!/usr/bin/env python3
"""Write the hypothesis-writing briefs: one per batch under data/briefs/<slug>-<batch>.md
52 hypotheses per chapter = 5 batches (B1: 8, B2: 8, B3: 8, B4: 8, B5: 8 -> 40) ... actually 6 batches: 9,9,9,9,8,8 = 52
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chapters import all_chapters, FIELDS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
BRIEFS = os.path.join(D, 'briefs')
os.makedirs(BRIEFS, exist_ok=True)
BATCH_SIZES = [8, 8, 8, 7, 7]   # 38? -> we want 52: 9,9,9,9,8,8 = 52
BATCH_SIZES = [9, 9, 9, 9, 8, 8]

def guide(ch, idx, b, start_no, count):
    qs = [s.strip() for s in ch['query'].split(',')]
    primary = qs[(b - 1) % len(qs)]
    secondary = ', '.join(qs[k % len(qs)] for k in (b, b + 1, b + 3) if k % len(qs) != (b - 1) % len(qs))
    ids = ', '.join(f"`{ch['prefix']}-{idx:02d}-{start_no + k:02d}`" for k in range(count))
    fname = f"hypotheses/{ch['prefix']}/{ch['slug']}-{b}.json"
    return f'''# Writing brief — chapter {idx:02d} · {ch['title']} · batch {b} of 6

**Field** `{ch['field']}` — {ch['field_title']} · **Chapter slug** `{ch['slug']}` · **File to write** `{fname}`
**Corpus code filters for this chapter** {','.join(ch['codes'])}
**Sub-topics to cover across the 6 batches of this chapter:** {', '.join(qs)}
**Your ids:** {ids}. **Your batch's primary sub-topic:** {primary}. Secondary angles for this batch: {secondary}. (Each of the six batches of this chapter is assigned a different primary sub-topic and is written independently; stay mostly in your lane, but range across mechanisms, scales and neighbouring disciplines.)

## Output format
A single JSON object `{{"chapter": "{ch['slug']}", "batch": {b}, "hypotheses": [ ...{count} objects... ]}}`. Every hypothesis object uses **exactly these keys**:

| key | type | requirement |
|---|---|---|
| `id` | string | one of your ids above, in order |
| `refs` | list of 6–12 strings | corpus ref ids of the **cited** papers, in the order of your numbered reference list. Must exist in the corpus (verify with `--list-refs`). First 3–5 should be the 2021–2026 anchor papers (target journals) that make this urgent; add 1–3 `K…`/`L…` pre-2021 classics where genuine; add 1–2 papers from a different discipline or journal family (cross-field bridge) for most entries. No duplicates. |
| `title` | string | ≤ 110 chars. A crisp declarative conjecture. Specific molecule, cell type, system or mechanism when possible; sentence case; no "we hypothesize that". |
| `card_short` | string | ≤ 48 chars. A short postcard label. |
| `card_text` | string | 1–2 sentences (120–320 chars). The whole conjecture in plain words. |
| `significance_if_true` | string | 2–4 sentences (350–750 chars). Start from the big question it answers and why it matters — conceptual, clinical, technological or societal. No hype. |
| `conjecture` | string | 1–2 sentences (180–420 chars). The precise, falsifiable statement: system, mechanism, direction, and predicted size/effect where possible. |
| `summary` | string | 1–3 paragraphs (800–1700 chars). What is known, what exactly is new here, the logic from evidence to hypothesis, and the key observation that would confirm it. Inline citations as [1], [1,3]. |
| `evidence` | list of 2–4 objects | each `{{"heading": str (≤ 64 chars), "text": str (380–950 chars)}}`. Each strand cites actual findings of the cited papers with inline [n]: concrete gene, protein, drug, cohort, dataset, result or effect size **as reported in what you read**. Never invent a number; if the abstract has none, describe qualitatively. |
| `limitations` | list of 3–5 strings | each 1–2 sentences: a **specific** pitfall or alternative explanation for *this* hypothesis (confounding, reverse causation, artifact, model-system gap, dose, specificity, generalisability). No boilerplate. |
| `followups` | list of 2–4 strings | concrete questions or experiments that follow if it holds, or decide between explanations. |
| `data_sources` | list of 2–5 strings | public datasets, cohorts, repositories or databases that could test it (real ones, normally ones named in the papers you read): GEO/ArrayExpress/ENCODE/TCGA/GTEx/UK Biobank/FinnGen/gnomAD/HCA/SRA/PRJNA/Zenodo/GISAID/PDB/EMDB/ICGC/CPTAC/DepMap/Materials Project/… with a short phrase on what each contains. |
| `approach` | string | `wet`, `dry`, or `both` — the main way to test it |
| `difficulty` | string | `low`, `medium`, or `high` — how hard to test |
| `topics` | list | 3–6 short topic tags |
| `bridge` | string | ≤ 90 chars, optional: if the hypothesis explicitly transfers a concept, method, molecule or dataset from another field — {', '.join(x[1] for x in FIELDS if x[0] != ch['field'])} — name it here |
| `related` | list | optional: 1–3 other ids in *your* batch that are intellectually linked |

## How to read deeply (do this; do not skip)
Run from the project root `/Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research`:
- `python3 pipeline/search.py "free text query" --n 12 --chars 500` — TF-IDF semantic search over 84,750 papers (2021–2026 target journals + pre-2021 classics). Filters: `--journal nature,science,cell,nat-medicine,nejm,lancet,jama,...` `--code {','.join(ch['codes'])}` `--year 2021-2026` `--full` for the complete abstract `--classic` for pre-2021 classics only `--exclude-refs X01234,K00017`. Takes ~2 s per call.
- `python3 pipeline/search.py --list-refs X01234,K00017 --chars 1200` (add `--full`) — verify exact title/journal/year/abstract before citing.
- Pre-mined seeds for this chapter: `data/plan/{ch['slug']}.seed.json` — 95 core papers, 26 cross-field bridge papers, 8 classics (700-char abstracts). Read it first: `python3 -c "import json;d=json.load(open('data/plan/{ch['slug']}.seed.json'));[print(p['ref'],p['year'],p['journal'],'|',p['title']) for p in d['papers']+d['bridges']+d['classics']]"`.

Workflow (budget your effort: **aim for about 20 tool calls in total**, then write):
1. In ONE Bash call, print the seed titles and 700-char abstracts from `data/plan/{ch['slug']}.seed.json` (e.g. `python3 -c "import json;d=json.load(open('data/plan/{ch['slug']}.seed.json'));[print(p['ref'],p['year'],p['journal'],'|',p['title'],'\n  ',p['abstract'][:420]) for p in d['papers']+d['bridges']+d['classics']]"`). The seeds already give you ~129 grounded papers: 95 core, 26 cross-field bridges, 8 classics.
2. Run **8–10 searches in total** (batch 2–3 queries per Bash call using a `for q in ...; do python3 pipeline/search.py "$q" --n 8 --chars 450; done` loop to save calls): 3–4 on your primary sub-topic and its mechanisms, 2–3 cross-field (a method or concept from physics/AI/materials/ecology/clinical science/evolutionary theory applied here), 1–2 on tensions ("contradictory", "however", "challenges", "remains unclear", "controversial", "failed", "sex difference", "negative"), and 1–2 for pre-2021 anchors if the seeds' classics are not enough. Use `--full` or `--list-refs X01234,K00017 --full` in one batched call (comma-separated ids) to verify the exact records of every paper you will cite.
3. Read carefully the full abstracts of the seeds and of your top hits (aim for ~20–30 distinct papers understood, not hundreds skimmed). Then STOP searching.
4. Think like a scientist at the edge of the field: what does the 2021–2026 literature make **newly possible to conjecture** that nobody has stated? Use mechanisms across scales (molecule → cell → tissue → organism → population → planet) and concepts from other fields. Productive families:
   - **Mechanistic synthesis**: two solid findings in different sub-fields that have never been connected imply a third. "Because A (field 1) and B (field 2), C should be true."
   - **Tension resolution**: a contradiction between two solid papers implies a hidden variable (cell state, sex, age, time of day, tissue, diet, microbiome, dose, species, assay). "The discrepancy between X and Y is explained by Z."
   - **Generalisation / boundary**: a mechanism found in one system (mouse, cell line, one crop, one tumour type) predicts something specific in another (human, another organ, wild population, another crop), or predicts where it must fail.
   - **Method or concept transfer**: a quantitative tool or idea (causal inference, information theory, network science, ecology's coexistence theory, economics' contract theory, condensed-matter physics, control theory, clinical-trial designs, neuroscience's predictive coding or criticality) applied to a problem where it has not been used.
   - **Reinterpretation of public data**: testable now by re-analysing existing data (give concrete `data_sources`).
5. Write {count} **distinct, non-overlapping** hypotheses. Each must be **important** (answers a big question or unlocks an area), **grounded** (rests on real cited findings), **consequential** (you can say what changes if true), and **falsifiable** (some observation would kill it). No vague "more research is needed"; no generic "AI could help"; do not restate a cited paper's own conclusion as the conjecture — the conjecture must go **beyond** the papers and be something a specialist would find genuinely interesting. Avoid hypotheses that only one narrow cell line or one county could care about unless they generalise. Vary the five families above across the batch; include at least 3 entries with a `bridge` string.
6. Write the file **in a single Bash heredoc** (`cat > {fname} <<'JSON' ... JSON`) or a Write tool call. Keep each hypothesis tight: evidence strands 400–800 chars, summary 800–1300 chars, significance 400–650 chars. Do not write a Python script that builds the JSON piecemeal — one heredoc is fastest.
7. Run `python3 pipeline/validate_hyp.py {fname}` once; fix any ERROR (and sensible WARNs such as uncited refs or News/Editorial citations) with a small Edit or a quick sed/python patch; re-run the validator until exit code 0. Then stop and summarise.
8. Return a concise summary: the {count} titles and one line on the range of fields bridged.

Tone: precise, sober, like the best *Nature* News & Views or a strong grant's Specific Aims; plain English, no marketing adjectives, no overstatement of certainty. All content in **English**. Do not edit files outside your own output file.
'''

def main():
    chs = all_chapters()
    n = 0
    for i, ch in enumerate(chs, 1):
        os.makedirs(os.path.join(ROOT, 'hypotheses', ch['prefix']), exist_ok=True)
        no = 1
        for b, cnt in enumerate(BATCH_SIZES, 1):
            open(os.path.join(BRIEFS, f"{ch['slug']}-{b}.md"), 'w', encoding='utf-8').write(guide(ch, i, b, no, cnt))
            no += cnt; n += 1
    print('wrote', n, 'batch briefs for', len(chs), 'chapters')
if __name__ == '__main__':
    main()
