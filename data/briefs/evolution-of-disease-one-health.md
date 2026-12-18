# Writing brief — 37 · Evolution of disease and One Health

**Field** `planet` — Evolution, Ecology & the Living Planet · **Chapter slug** `evolution-of-disease-one-health` · **Prefix** `PLN`
**Corpus codes (for search filters)** U,C,E
**Sub-topics this chapter must cover:** zoonotic spillover, evolutionary medicine, antimicrobial resistance evolution, cancer evolution, virulence evolution, pathogen phylodynamics, wildlife disease, vector ecology, pandemic preparedness

## Your output
Write a single JSON file `hypotheses/PLN/evolution-of-disease-one-health-1.json` (8 hypotheses) and `hypotheses/PLN/evolution-of-disease-one-health-2.json` (4 hypotheses) — **12 hypotheses in total**. Every hypothesis is an object with exactly these keys:

| key | type | requirement |
|---|---|---|
| `id` | string | `PLN-37-01` … `-12` |
| `refs` | list of ±8 strings | corpus ref ids of the **cited** papers, in the order of your numbered reference list (e.g. `["X01234","K00017", ...]`). Must come from `data/corpus_all.jsonl` (search tools below). The first 2–4 should be the anchor 2021–2026 papers from the target journals that make this hypothesis urgent; include 1–3 `K…`/`L…` pre-2021 classics where genuine; include 1–2 papers from a **different** discipline (cross-field bridge) most entries. Minimum 5, maximum 12. No duplicates. |
| `title` | string | ≤ 110 characters. A crisp declarative conjecture, like "Blocking X in Y may reverse Z" / "A subset of … (…)". Specific molecule, cell type, system or mechanism when possible; no "we hypothesize that". Sentence case. |
| `card_short` | string | ≤ 48 characters. A short label, like the title of a postcard. |
| `card_text` | string | 1–2 sentences (150–300 chars). The whole conjecture in plain words. |
| `significance_if_true` | string | 2–4 sentences (380–700 chars). Start from the big question this answers and why it matters — conceptual, clinical, technological or societal. Avoid hype and adjectives like "groundbreaking". |
| `conjecture` | string | 1–2 sentences (200–420 chars). The precise, falsifiable statement (population, mechanism, direction, predicted size/effect). |
| `summary` | string | 1–3 paragraphs (~900–1600 chars). What is known and what exactly is new here; the logic that leads from the evidence to the hypothesis; what observation would confirm it. Use inline citations like [1] or [1,3]. |
| `evidence` | list of 2–4 objects | each `{"heading": str (≤ 60 chars), "text": str (~450–900 chars)}`. Each strand cites actual findings of cited papers with inline [n] citations: the concrete gene, protein, drug, cohort, dataset, result or effect size **as reported in the source you saw** (search the corpus for real numbers). Do not invent numbers. If no number is available in the abstract, describe the finding qualitatively. |
| `limitations` | list of 3–5 strings | each 1–2 sentences, each a **specific** pitfall or alternative explanation for *this* hypothesis (confounding, reverse causation, artifact, model-system gap, dosage, specificity, generalisability). Not boilerplate. |
| `followups` | list of 2–4 strings | each a concrete question or experiment that would follow *if* the hypothesis holds, or would decide between competing explanations. |
| `data_sources` | list of 2–5 strings | public datasets, cohorts, repos, databases that could be used to test it, **realistic and usually findable via the papers you saw**: GEO/ArrayExpress accession, PDB/EMDB, UK Biobank / FinnGen / TCGA / GTEx / HCA / gnomAD / ENCODE / Human Microbiome Project / All of Us / GEO / SRA / PRJNA / Zenodo / GISAID / ICGC / CPTAC / DepMap / PDB / Materials Project / OQMD / etc.; include a short phrase on what it contains. |

### Optional but encouraged
`bridge` (string, ≤ 90 chars): if the hypothesis explicitly transfers a concept, method, molecule or dataset from one of these other fields — Biomedicine, Immunity & Clinical Translation, Molecular & Cellular Life, Brain, Mind & Behaviour, Matter, Energy, Computation & Engineering.
`approach`: one of `wet`, `dry`, `both` (main way to test it). `difficulty`: one of `low`, `medium`, `high` (how hard to test). `topics`: list of 3–6 short topic tags. `related`: list of 1–3 other hypothesis ids you created in this chapter that are intellectually linked.

## How to read deeply (do this, don't skip)
Tools (run from the project root `/Users/bdba/Desktop/cursor_project_ww/1219-new-hypotheses-from-everyday-unpadded-research`):
- `python3 pipeline/search.py "free text query" --n 12 --chars 500` — TF-IDF semantic search across 84,750 papers. Filters: `--journal nature,science,cell,nat-medicine,nejm,lancet,jama,...` `--code U,C,E` `--year 2021-2026` `--full` for the complete abstract `--classic` for pre-2021 classics. Use `--exclude-refs` to avoid re-reading the same papers.
- `python3 pipeline/search.py --list-refs X01234,K00017 --chars 1200` — fetch the exact records by ref id to verify a citation before you use it.
- Pre-mined seeds for this chapter: `data/plan/evolution-of-disease-one-health.seed.json` (95 core papers, 26 cross-field bridges, 8 classics; each with a 700-char abstract). Read it first.
- `data/plan/_overview.md` lists journals and counts.

Expected workflow:
1. Read the seed file titles/abstracts; run at least **6–10 different searches**: one per sub-topic, 2–3 cross-field searches (e.g. a method from physics/AI/materials applied here, or a clinical/ecological parallel), and 1–2 searches for **tensions**: contradictory findings, null results, replication failures, "however/contrary/challenge/remains unclear/controversial", sex differences, negative trials.
2. Read the full abstracts (`--full`) of at least **35 distinct papers** before writing; verify every ref id you will cite.
3. Think like a scientist at the edge of the field: what does the 2021–2026 literature make **newly possible to conjecture** that nobody has stated? Use mechanisms, mechanisms across scales (molecule → cell → tissue → organism → population → planet), and methods from other fields. Good hypothesis families:
   - **Mechanistic synthesis**: two well-established findings in different sub-fields that have not been connected imply a third.
   - **Tension resolution**: a contradiction between two solid papers implies a hidden variable (cell state, sex, time of day, tissue, microbiome, dose, species). "The discrepancy between X and Y may be explained by Z" is a conjecture.
   - **Generalisation / boundary**: a mechanism found in one system (mouse, cell line, one crop, one tumour type) predicts something specific in another (human, another organ, wild population, another crop, another pathogen), or predicts where it should *fail*.
   - **Method or concept transfer** (the cross-field bread and butter): e.g. causal inference / physics / information theory / ecology / economics concept transferred to a biomedical or molecular problem; a clinical-trial design idea transferred to ecology; a condensed-matter idea applied to the cytoskeleton; a neuroscience concept (predictive coding, criticality) applied to tumours or microbiomes.
   - **Reinterpretation of existing data**: the hypothesis is testable *now* by re-analysing public data (so `data_sources` are concrete).
4. Write 12 **distinct, non-overlapping** hypotheses. They must be **important** (answer a big question or unlock a large area), **grounded** (each rests on real cited findings), **consequential** (you can state what changes if true), and **falsifiable** (there is an observation that would kill it). No vague "more research is needed" entries; no generic "AI could help" entries; no re-statements of the paper's own conclusion as if it were a new conjecture — the conjecture must go **beyond** what the cited papers claim, and be something a specialist would find genuinely interesting.
5. Write the files, then validate: `python3 pipeline/validate_hyp.py hypotheses/PLN/evolution-of-disease-one-health-1.json hypotheses/PLN/evolution-of-disease-one-health-2.json` (checks schema, ref ids exist in the corpus, no duplicate titles, citation numbering matches refs). Fix until it passes.

Tone: precise, sober, like the best of *Nature* News & Views or a strong grant Specific Aims page; British or American spelling consistently; plain English, no marketing language; do not overstate certainty. Write **English** content (the site is English-first; a Chinese translation layer follows separately).
